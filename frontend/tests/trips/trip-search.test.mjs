import assert from "node:assert/strict";
import { test } from "node:test";
import { filterTrips } from "../../src/trips/filterTrips.ts";

const first = Object.freeze({
  id: "1",
  title: "Летние каникулы",
  destination: "Казань",
});
const second = Object.freeze({
  id: "2",
  title: "Выходные",
  destination: "Пермь",
});
const third = Object.freeze({
  id: "3",
  title: "Казань с друзьями",
  destination: "Татарстан",
});
const trips = Object.freeze([first, second, third]);

test("filters by title or destination regardless of case", () => {
  assert.deepEqual(filterTrips(trips, "КАНИКУЛ"), [first]);
  assert.deepEqual(filterTrips(trips, "пЕРМ"), [second]);
  assert.deepEqual(filterTrips(trips, "каЗАНЬ"), [first, third]);
});

test("clearing the query restores every trip in the original order", () => {
  assert.deepEqual(filterTrips(trips, "перм"), [second]);
  assert.deepEqual(filterTrips(trips, ""), trips);
  assert.deepEqual(trips, [first, second, third]);
});

test("nonmatching and special-character queries return an empty result", () => {
  assert.deepEqual(filterTrips(trips, "несуществующая поездка"), []);
  assert.deepEqual(filterTrips(trips, ".*"), []);
});

test("empty lists are handled for both empty and nonempty queries", () => {
  assert.deepEqual(filterTrips([], ""), []);
  assert.deepEqual(filterTrips([], "казань"), []);
});
