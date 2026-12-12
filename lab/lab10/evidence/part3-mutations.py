"""Execute unchanged acceptance tests against broken temporary source copies."""
import io,json,subprocess,sys,tarfile,tempfile,time
from pathlib import Path

root=Path.cwd()
sha=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
archive=subprocess.check_output(['git','archive',sha])
python=str(root/'backend/.venv/bin/python')
cases=[
 ('owner-check','app/access.py','    if row["owner_id"] != user_id:\n','    if False:  # deliberately disabled owner check\n','tests/mvp/test_s6.py::test_event_owner_not_organizer_and_route_resort'),
 ('numeric-sort','app/events/route.py','            int(event["id"]),','            event["id"],','tests/mvp/test_s4.py::test_two_route_responses_numeric_order_and_owner'),
 ('session-revocation','app/auth/repository.py','AND revoked_at IS NULL AND expires_at>:now','AND expires_at>:now','tests/mvp/test_s3.py::test_guest_origin_and_revoked_cookie_a22'),
 ('atomic-membership','app/trips/repository.py','        conn.execute(\n            text("INSERT INTO memberships','        conn.commit()  # deliberately commit trip before membership\n        conn.execute(\n            text("INSERT INTO memberships','tests/mvp/test_s3.py::test_membership_failure_rolls_back_trip'),
 ('ignored-trip-fields','app/trips/repository.py','UPDATE trips SET title=:title,start_date=:start_date,end_date=:end_date,destination=:destination','UPDATE trips SET title=title,start_date=:start_date,end_date=:end_date,destination=destination','tests/mvp/test_part3_acceptance.py::test_trip_patch_every_field_persists_for_both_members'),
 ('ignored-event-fields','app/events/repository.py','UPDATE events SET title=:title,event_date=:event_date,event_time=:event_time,description=:description,location=:location','UPDATE events SET title=title,event_date=:event_date,event_time=:event_time,description=description,location=location','tests/mvp/test_part3_acceptance.py::test_event_patch_every_field_and_clear_optional_values'),
 ('post-only-origin','app/trips/routes.py','if method != "GET" and request.headers.get("origin") != public_origin:','if method == "POST" and request.headers.get("origin") != public_origin:','tests/mvp/test_part3_acceptance.py::test_s6_wrong_or_missing_origin_has_no_writes'),
 ('missing-row-lock','app/access.py','+ (" FOR UPDATE" if lock else "")','+ ""','tests/mvp/test_part3_acceptance.py::test_add_event_holds_trip_row_lock_during_counter_allocation'),
]
results=[]
with tempfile.TemporaryDirectory(prefix='travelmate-part3-mutants-') as directory:
    copy=Path(directory)
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        source.extractall(copy,filter='data')
    assert copy.resolve()!=root.resolve()
    # One baseline batch proves all selected tests work on unchanged code.
    command=[python,'-m','pytest','-q',*[case[4] for case in cases]]
    before=time.monotonic(); baseline=subprocess.run(command,cwd=copy/'backend')
    measured=time.monotonic()-before
    print(json.dumps({'baseline_exit_code':baseline.returncode,'elapsed_seconds':measured,'command':command}),flush=True)
    if baseline.returncode:raise SystemExit('Baseline not green; mutants invalid')
    estimate=measured*len(cases)
    print(json.dumps({'estimated_mutant_seconds':estimate,'investigation_threshold_seconds':2*estimate,'budget':'tokens/credits unavailable'}),flush=True)
    series=time.monotonic()
    for name,path,old,new,test in cases:
        file=copy/'backend'/path
        original=file.read_text()
        assert original.count(old)==1,(name,'mutation anchor')
        file.write_text(original.replace(old,new,1))
        command=[python,'-m','pytest','-q',test]
        before=time.monotonic()
        print('MUTATION:',name,'COMMAND:',json.dumps(command),flush=True)
        try:
            controls={
                'ignored-trip-fields':'tests/mvp/test_s6.py::test_trip_patch_merged_dates_and_participant_refusal',
                'ignored-event-fields':'tests/mvp/test_s6.py::test_event_owner_not_organizer_and_route_resort',
                'post-only-origin':'tests/mvp/test_s6.py',
            }
            if name in controls:
                control=subprocess.run([python,'-m','pytest','-q',controls[name]],cwd=copy/'backend')
                print(json.dumps({'old_test_control':name,'exit_code':control.returncode}),flush=True)
                if control.returncode:raise SystemExit('Expected old selected tests to miss this review gap')
            result=subprocess.run(command,cwd=copy/'backend')
        finally:file.write_text(original)
        entry={'name':name,'file':path,'before':old,'after':new,'test':test,'exit_code':result.returncode,'elapsed_seconds':time.monotonic()-before}
        results.append(entry)
        print(json.dumps(entry),flush=True)
        if result.returncode!=1:raise SystemExit('Mutant must fail assertions, not collection/environment')
        if time.monotonic()-series>2*estimate:
            raise SystemExit('Mutation series exceeded 2x estimate; investigate')
(root/'lab/lab10/evidence/part3-mutation-results.json').write_text(json.dumps({'source_sha':sha,'baseline_exit_code':baseline.returncode,'cases':results},indent=2)+'\n')
print('PASS: eight meaningful violations detected by unchanged tests; working source untouched')
