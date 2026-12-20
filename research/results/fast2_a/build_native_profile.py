"""Build an instrumented copy of the locked native evaluator for profiling only."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys


def edit(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unrecognized native source boundary: {old}")
    return source.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bench", type=Path)
    parser.add_argument("build", type=Path)
    parser.add_argument("--sample-hot", action="store_true")
    args = parser.parse_args()
    args.build.mkdir(parents=True, exist_ok=False)
    inputs = {
        "f4batch.cpp": "222efbea9ad557fb8a45045e121c5561255565d1d24038dacb72b69f7e802b43",
        "segments.inc": "f61d80589fa6b6a5676f5d88815a3663da0b25189b37b4e6b9525d69c7ac710f",
    }
    for name, digest in inputs.items():
        blob = (args.bench / name).read_bytes()
        if hashlib.sha256(blob).hexdigest() != digest:
            raise ValueError(f"Unrecognized {name}")
    cpp = (args.bench / "f4batch.cpp").read_text(encoding="utf-8")
    cpp = edit(cpp, "#include <algorithm>", """#include <algorithm>
#include <chrono>
#include <cstdint>
#include <map>
#include <string>
using PhaseTotals = std::map<std::string, double>;
using PhaseClock = std::chrono::steady_clock;
struct PhaseTimer {
 PhaseTotals& totals;
 const char* key;
 PhaseClock::time_point start = PhaseClock::now();
 ~PhaseTimer() {
   totals[key] += std::chrono::duration<double>(PhaseClock::now()-start).count();
 }
};""")
    cpp = edit(cpp, "struct Graph {", """struct Graph {
 PhaseTotals profile;""")
    cpp = edit(cpp, "double beforeDist,double beforeWait,int pk,int dl){",
               "double beforeDist,double beforeWait,int pk,int dl){\n   PhaseTimer total{profile,\"native_batch_s\"};")
    cpp = edit(cpp, "auto simulation=[&](){",
               "auto simulation=[&](){\n     PhaseTimer timer{profile, collecting ? \"base_fcfs_s\" : \"full_fcfs_s\"};")
    cpp = edit(cpp, '#include "segments.inc"', """#include "segments.inc"
      if(!quick) {
         ++profile[!independent ? "fallback_dependency_routes" : L<24 ? "fallback_short_routes" :
                   P==D ? "fallback_same_factory_routes" : force_full ? "fallback_forced_routes" :
                   "fallback_segment_validation_routes"];
      }""")
    cpp = edit(cpp, "x=segments(p,q,top,candidateTail,routeKm,stopCount);++accelerated;",
               """PhaseTimer timer{profile,"segment_forecast_and_features_s"};
             x=segments(p,q,top,candidateTail,routeKm,stopCount);++accelerated;
             ++profile["segment_candidates"];""")
    cpp = edit(cpp, "double top=load[p];\n        if(top+qty>cap){capacity+=L-p+1;continue;}", """double top;
        {
          PhaseTimer timer{profile,"candidate_pickup_feasibility_s"};
          top=load[p];
          if(top+qty>cap){capacity+=L-p+1;continue;}
        }""")
    cpp = edit(cpp, "if(q>p){\n             if(load[q-1]", """{
          PhaseTimer timer{profile,"candidate_delivery_feasibility_s"};
          if(q>p){
             if(load[q-1]""")
    cpp = edit(cpp, "if(quick)advanceQ(p,q-1);", """if(quick){
               PhaseTimer advance{profile,"segment_prefix_advance_s"};
               advanceQ(p,q-1);
             }""")
    cpp = edit(cpp, "if(load[q]!=load[p]){++lifo;continue;}\n          Row x;",
               "if(load[q]!=load[p]){++lifo;continue;}\n          }\n          Row x;")
    cpp = edit(cpp, "nodes.resize(N);trial.clear();",
               """PhaseTimer timer{profile,"fallback_candidate_s"};
          ++profile["fallback_candidates"];
          {
          PhaseTimer generation{profile,"fallback_trial_generation_s"};
          nodes.resize(N);trial.clear();""")
    cpp = edit(cpp, "routes[v].swap(trial);\n          if(!reuse", "routes[v].swap(trial);\n          }\n          if(!reuse")
    cpp = edit(cpp, "if(!reuse || !unchanged_others(v))simulation();",
               """bool incremental = false;
          if(reuse) {
            PhaseTimer attempt{profile,"incremental_fcfs_attempt_s"};
            incremental = unchanged_others(v);
          }
          ++profile[incremental ? "incremental_fcfs_candidates" :
                     reuse ? "full_fcfs_incremental_failed_candidates" : "full_fcfs_queued_candidates"];
          if(!incremental)simulation();
          PhaseTimer metrics{profile,"fallback_features_s"};""")
    cpp = edit(cpp, "double value=score(x,cap);", """double value;
          {
            PhaseTimer timer{profile,"native_s_eval_s"};
            value=score(x,cap);
          }""")
    cpp = edit(cpp, "return py::make_tuple(winners,feasible,lifo,capacity,globalMin,globalMax,zeros,score.divs,score.sat);",
               """profile["feasible_candidates"] += feasible;
   profile["lifo_rejected_candidates"] += lifo;
   profile["capacity_rejected_candidates"] += capacity;
   return py::make_tuple(winners,feasible,lifo,capacity,globalMin,globalMax,zeros,score.divs,score.sat);""")
    cpp = edit(cpp, "PYBIND11_MODULE(f4batch,m)", "PYBIND11_MODULE(f4batch_profile,m)")
    cpp = edit(cpp, 'py::class_<Graph>(m,"Graph")',
               'py::class_<Graph>(m,"Graph",py::module_local()).def_readonly("profile",&Graph::profile)')
    segments = (args.bench / "segments.inc").read_text(encoding="utf-8")
    if args.sample_hot:
        cpp = edit(cpp, 'struct PhaseTimer {', '''static bool sample_phase() {
   static thread_local uint64_t state = 0x12345678;
   state = state * 6364136223846793005ULL + 1;
   return (state >> 56) == 0;
}
struct SampleTimer {
 PhaseTotals& totals;
 const char* key;
 bool sampled = sample_phase();
 PhaseClock::time_point start = sampled ? PhaseClock::now() : PhaseClock::time_point{};
 ~SampleTimer() {
   if(sampled) totals[key] += 256 * std::chrono::duration<double>(PhaseClock::now()-start).count();
 }
};
struct PhaseTimer {''')
        cpp = cpp.replace('PhaseTimer timer{profile,', 'SampleTimer timer{profile,')
        cpp = cpp.replace('PhaseTimer advance{profile,', 'SampleTimer advance{profile,')
        cpp = cpp.replace('PhaseTimer generation{profile,', 'SampleTimer generation{profile,')
        cpp = cpp.replace('PhaseTimer attempt{profile,', 'SampleTimer attempt{profile,')
        cpp = cpp.replace('PhaseTimer metrics{profile,', 'SampleTimer metrics{profile,')
        cpp = cpp.replace('++profile["segment_candidates"];', '')
        cpp = cpp.replace('++profile["fallback_candidates"];', '')
        start = cpp.index('          ++profile[incremental ?')
        end = cpp.index('          if(!incremental)', start)
        cpp = cpp[:start] + cpp[end:]
        cpp = edit(cpp, '          double d=prefix[v];', '          double d;\n          { SampleTimer phase{profile,"fallback_distance_s"};\n          d=prefix[v];')
        cpp = edit(cpp, '          double tard=0,', '          }\n          SampleTimer accounting{profile,"fallback_slack_tardiness_s"};\n          double tard=0,')
        cpp = edit(cpp, '   PhaseTimer total{profile,"native_batch_s"};', '   PhaseTimer total{profile,"native_batch_s"};\n   const auto accelerated_start = accelerated;')
        cpp = edit(cpp, '   profile["feasible_candidates"] += feasible;', '   profile["segment_candidates"] += accelerated - accelerated_start;\n   profile["fallback_candidates"] += feasible - (accelerated - accelerated_start);\n   profile["feasible_candidates"] += feasible;')
        cpp = edit(cpp, '   bool collecting=true;', '''   bool collecting=true;
   vector<vector<size_t>> baseline_event_index(n);
   size_t baseline_events=0;
   for(int v=0;v<n;v++)baseline_event_index[v].resize(routes[v].size());''')
        cpp = edit(cpp, '        const Node &z=nodes[e.i==-1?cur[e.v]:routes[e.v][e.i]];', '''        if(collecting){
            if(e.i>=0)baseline_event_index[e.v][e.i]=baseline_events;
            ++baseline_events;
         }
         const Node &z=nodes[e.i==-1?cur[e.v]:routes[e.v][e.i]];''')
        cpp = edit(cpp, '          if(!incremental)simulation();', '''          if(!incremental){
            if(!independent && baseline_events && sample_phase()){
               size_t common=0;
               while(common<old.size() && common<routes[v].size() &&
                     old[common]==routes[v][common])++common;
               // Stop before processing the shared predecessor that would
               // emit a different next event. No prefix is claimed at j=0.
               profile["checkpoint_sample_count"]+=1;
               profile["checkpoint_sample_baseline_events"]+=baseline_events;
               if(common)profile["checkpoint_sample_reusable_events"]+=
                   baseline_event_index[v][common-1];
            }
            simulation();
          }''')
        segments = edit(segments, '   double latestNew=max', '   double latestNew;\n   Summary z;\n   { SampleTimer phase{profile,"segment_slack_tardiness_s"};\n   latestNew=max')
        segments = edit(segments, '   Summary z=middle;', '   z=middle;')
        segments = edit(segments, '   double d=walk+', '   }\n   double d,km2;\n   { SampleTimer phase{profile,"segment_distance_s"};\n   d=walk+')
        segments = edit(segments, ', km2=walkKm+', '; km2=walkKm+')
        segments = edit(segments, '   tailOut=max', '   }\n   tailOut=max')
    (args.build / "f4batch_profile.cpp").write_text(cpp, encoding="utf-8")
    (args.build / "segments.inc").write_text(segments, encoding="utf-8")
    setup = """from setuptools import setup, Extension
import pybind11
setup(name="f4batch_profile", ext_modules=[Extension(
    "f4batch_profile", ["f4batch_profile.cpp"], language="c++",
    include_dirs=[pybind11.get_include()], extra_compile_args=["/O2", "/std:c++17", "/fp:strict"],
)])
"""
    (args.build / "setup.py").write_text(setup, encoding="utf-8")
    subprocess.run([sys.executable, "setup.py", "build_ext", "--inplace"], cwd=args.build, check=True)


if __name__ == "__main__":
    main()
