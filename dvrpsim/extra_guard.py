"""Collect the original event clock so long routing decisions can stop between groups."""
from time import perf_counter

def bind(a):
    mod=a._E04.runner
    original=mod.step_simulation_event
    def instrument(model,started,wall_seconds,max_simulation_seconds):
        if wall_seconds!=a.ROLLOUT_WALL_SECONDS:raise RuntimeError("Unexpected time limit")
        if not hasattr(model,'_speed_guard'):
            model._speed_guard=(started,wall_seconds)
        return original(model,started,wall_seconds,max_simulation_seconds)
    mod.step_simulation_event=instrument
    a.install_worker_adapters()
