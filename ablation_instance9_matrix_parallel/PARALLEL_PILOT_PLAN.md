# Paired pilot ? ch?a th?c thi, c?n quy?n rollout ri?ng

Kh?a A1 Train55/depth5/nodes63/seed42/simulator0/NEW/full retention. D?ng c?ng orderedG0, kh?ng s?a configuration. Pilot ?? xu?t t?i ?a20 logical requests: M0?M4 serialw1 v?parallelw2, sau ?? process m?i resume M5?M9 ?m?i namespace. ??y l?10c?y ?2execution; actualattempts c? th? l?n h?n do retry, ph?i kh?a ri?ng ng?n s?ch attempts tr??c ch?y. Kh?ng v??t pilot ho?c sang generation m?i/Test.

Tr??c ch?y: ki?m trainer/rollout Windows v?WSL, active locks, identity, RAM/disk; x?c nh?n t?t c? namespace cursor 0/cache empty (offline checks ch? h?p l? tr??c ch?y). N?u ?? c? output, ki?m receipt tr??c khi resume; kh?ng x?a ?? l?m cold cache. Smoke ch? import, kh?ng simulation. Kh?ng d?ng A1 serial c? c?5startup-invalid.

1. Cho ph?p th?c thi ri?ng; ?? xu?t budget c?ng20attempts k? c? retries, kh?ng ch?20requests. C?n monitor ch?n kh?i ch?y attempt ti?p theo khi h?tbudget; controller hi?n ch?a c? shared attempt-budget counter, n?n **kh?ng ch?y pilot retry t? ??ng v??tbudget**. N?u kh?ng c? c? ch? n?y, xin ph?p budget t?i ?a60attempts theo2retries/request tr??c ch?y.
2. Ch?yw1 first5; x?c minh J/distance/tardiness, feasibility/scorer, tree/fingerprint/owner/receipt. N?u l?i k? thu?t d?ng, kh?ng d?a v?o J t?t/x?u.
3. Ch?yw2 first5; so s?nh t?ng member v?i serial, exactDecimal score v?provenance; kh?ng so s?nh protocol SHA b?ng nhau v? execution kh?c. So s?nh evaluation fingerprint.
4. Process m?i th?m5 m?i namespace. MaxTrainMembers 5 l? b? sung; cursors5?10. So s?nh0?9, kh?ng duplicate/missing fitness, ordered commit, population/RNG/cache/trace. Prefetch ph?i stop10.
5. X?c nh?n PAUSED_AFTER_TRAIN_MEMBERS, kh?ng workers/rollout orphans, locks nh?. Gi? checkpoint.

C?c l?nh ? RUN_COMMANDS.md c? -Execute; kh?ng t? ch?y. Crash/in-flight fixture th?c ph?i d?ng namespace ri?ng v? budget b? sung; kh?ng kill A1 nghi?n c?u. Gates timeout/atomic/source drift ?? c? synthetic, kh?ng thay th? real crash recovery.

Ch? PASS khi t?t c? member h?p l? ho?c domain invalid gi?ng reference ??ng policy, independent scorer/receipt ??y ??, cursor/RNG/order ??ng v?kh?ng orphan. Kh?ng coi exitcode0 l? fitnessPASS. N?u sai kh?c d?ng v?t?m member/candidate ??u ti?n li?n quan; kh?ng ch?nh GP ?? ?p k?t qu? gi?ng nhau.
