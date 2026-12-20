type SearchableTrip = { title: string; destination: string };

export function filterTrips<T extends SearchableTrip>(
  items: readonly T[],
  query: string,
): readonly T[] {
  void items;
  void query;
  throw new Error("Trip search is not implemented");
}
