type SearchableTrip = { title: string; destination: string };

export function filterTrips<T extends SearchableTrip>(
  items: readonly T[],
  query: string,
): readonly T[] {
  const search = query.toLowerCase();
  return items.filter(
    (trip) =>
      trip.title.toLowerCase().includes(search) ||
      trip.destination.toLowerCase().includes(search),
  );
}
