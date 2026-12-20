"""Worker-local immutable DPDP input cache and native graph reuse for saved-tree replay."""
from pathlib import Path
from types import MappingProxyType


class StaticInputs:
    def __init__(self):
        self.tables = {}
        self.graphs = {}
        self.graph_builds = 0

    def install(self, parser):
        for name, keys in (
            ("__read_locations", ("locations",)),
            ("__read_routes", ("travel_times", "distances")),
        ):
            original = getattr(parser, name)
            setattr(parser, name, self.cached_reader(original, keys))

    def cached_reader(self, original, keys):
        def read(problem, filename):
            path = Path(filename).resolve()
            stat = path.stat()
            key = (keys, path, stat.st_size, stat.st_mtime_ns)
            if key not in self.tables:
                original(problem, filename)
                if keys == ("locations",):
                    problem["locations"] = {
                        name: MappingProxyType(row) for name, row in problem["locations"].items()
                    }
                self.tables[key] = tuple(MappingProxyType(problem[name]) for name in keys)
            problem.update(zip(keys, self.tables[key]))
        return read

    def graph_factory(self, original):
        def prepare(snapshot):
            private = snapshot.view.private_data
            locations = tuple((loc.id, loc.resource.capacity) for loc in snapshot.view.locations)
            times, distances = private["travel_times"], private["distances"]
            if not isinstance(times, MappingProxyType) or not isinstance(distances, MappingProxyType):
                return original(snapshot)
            key = (id(times), id(distances), locations,
                   private["docking_time"], private["unloading_time"], private["loading_time"])
            if key not in self.graphs:
                graph, index = original(snapshot)
                self.graphs[key] = (times, distances, graph, MappingProxyType(index))
                self.graph_builds += 1
            _, _, graph, index = self.graphs[key]
            return RolloutGraph(graph), index
        return prepare


class RolloutGraph:
    """The native graph retains a cumulative statistic. Report only this rollout's delta."""

    def __init__(self, graph):
        self.graph = graph
        self.first = graph.accelerated

    def batch(self, *args):
        return self.graph.batch(*args)

    @property
    def accelerated(self):
        return self.graph.accelerated - self.first
