# Resource benchmark ? thi?t k?, ch?a ???c th?c thi

Kh?ng d?ng elapsed E0 c?telemetry ho?c l?i startup ????c l??ng parallel. Ch?a ?? xu?t16worker l?t?i ?u. C?n real paired pilot tr??c.

Kh?a tr??c16 unique tree hashes c?a G0 (l?c tr?ng theo logical order, ch?n d?i complexity c? protected division), Train55/A1, evaluatorNEW, seed0, timeout/retentionfull nh?nhau. L?u FIXED_WORKLOAD.json tr??c xemfitness. D?ng namespacebenchmark ri?ngw1/2/4/8/16, cache empty, c?nglogicalrequests; kh?ng evolution. Kh?ng d?ng MaxTrainMembers16 n?u16occurrences ch?a duplicate v? kh?ng b?o ??m16unique rollouts.

Ng?n s?ch ?? xu?t80 **actual attempts** t?i ?a cho16trees?5levels; pilot benchmark n?mtrong80, retry t?nhv?ong?ns?ch. Driver hi?n ch? gi?i h?nrequests, ch?a c?globalattemptcounter; c?n budget guard trong harness benchmark tr??c c?pquy?nch?y. Kh?ng t? ch?y90/240attempts ??b?retry. Ch?y serial4c?y ??u l?m resourcepilot, sau??12 c?n l?i c?ngnamespace ???? reference 16. C?c m?c ti?p theo ch? khi peak RAM/disk/CPU ??d?ph?ng.

Preflight m?i m?c: kh?ng trainer/rollout kh?c, Windows/WSL v?locks r?; freeRAM l?n h?n reserve1 GiB c?ngpeakprocess ?o???c cho m?c k?ti?p v?margin; freeD l?n h?n projectedfullretention c?nl?i c?ngworkspace/reserve. Kh?ng m?c ??nh freeRAM l?c nh?nr?i ??cho16. Stop onunexpectedfitness/provenance/feasibility/scorer mismatch, resourcepressure ho?c retry/timeout ch?a gi?i th?ch.

?o b?ng monotonic start/end t?i coordinator; kh?ng c?ngworker elapsed th?nhwalltime. Resource sampling1s (process tree+job CPU/working set/private bytes/IO counters, systemCPU/freeRAM, D free/bytes). Metadata li?t k? samplingoverhead, monitoringquery count/wall, retry/timeout, submission/start/end/commit times ??t?nhqueue/idle. Peak sampledRAM c?th? b?l?spike; diskbytesretained kh?ng ph?i physicaldiskthroughput. C?n t?ch hai ??i l??ng.

WORKER_BENCHMARK.csv: workers,wall_seconds,completed,attempts,throughput,speedup,efficiency,peak_RAM,CPU,IO_bytes,retained_bytes,idle_seconds,retries,timeouts,monitoring_seconds. So m?i J/distance/tardiness v?i serialreference, full fingerprint v?result owner tr??c c?ng b?speedup. Checkpoint/resume pilot c?report ri?ng. M?tl?n/m?c ch? l?preliminary, c?OScache/order effects.

Ch?n s?worker theo throughput ?n??nh, correctness v?RAM/diskheadroom; kh?ng ch?n ch?v? CPU100%. V?walltime/speedup/throughput/RAM. Kh?ng kh?i ??ng full Training saubenchmark.
