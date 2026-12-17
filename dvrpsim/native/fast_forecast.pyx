# cython: language_level=3, boundscheck=False, wraparound=False
import heapq
from libc.math cimport isfinite
cdef inline double mx(double a,double b) noexcept:
    return a if a>=b else b
cdef inline double record(list rows, tuple node, double arrival, double start):
    cdef double docking=node[2], unloading=node[3], loading=node[4]
    cdef double leave=start+(docking+unloading+loading)
    rows.append(dict(factory=node[1],arrival=arrival,start=start,waiting=start-arrival,docking=docking,unloading=unloading,loading=loading,leave=leave,completion=dict.fromkeys(node[5],arrival)))
    return leave
cdef inline void enqueue(list queue, double now, double arrival, int serial, int v, int index):
    heapq.heappush(queue,(mx(now,arrival),arrival,serial,v,index))
cpdef dict forecast(list routes,list initial,list ids,double now,list caps,dict travel):
    cdef int n=len(routes),v,index,dest,origin,serial=0,mode,loc
    cdef double arrival,start,leave,departure
    cdef list queue=[],rows=[[] for _ in range(n)],port,route
    cdef dict ports={}
    cdef tuple cur,info,node,event
    # Modes: 1 ongoing current, 2 waiting current, 3 completed current, 4 in transit
    for v in range(n):
        info=initial[v]; mode=info[0]
        if mode!=1:continue
        cur=info[1];arrival=info[2];start=info[3];loc=cur[0]
        leave=record(rows[v],cur,arrival,start)
        if leave<now:raise ValueError('inconsistent service snapshot')
        if loc not in ports:ports[loc]=[now]*caps[loc]
        port=ports[loc];port[port.index(now)]=leave
        route=routes[v]
        if route:
            dest=route[0][0];serial+=1;enqueue(queue,now,leave+(0 if loc==dest else travel[loc,dest]),serial,v,0)
    for port in ports.values():heapq.heapify(port)
    for v in range(n):
        info=initial[v];mode=info[0];route=routes[v]
        if mode==2:
            serial+=1;enqueue(queue,now,info[2],serial,v,-1)
        elif mode==3 or mode==4:
            if route:
                origin=info[4];dest=route[0][0];departure=info[5]
                serial+=1;enqueue(queue,now,departure+(0 if origin==dest else travel[origin,dest]),serial,v,0)
    while queue:
        event=heapq.heappop(queue);arrival=event[1];v=event[3];index=event[4];route=routes[v]
        node=initial[v][1] if index==-1 else route[index];loc=node[0]
        if loc not in ports:ports[loc]=[now]*caps[loc]
        port=ports[loc];start=mx(arrival,heapq.heappop(port));leave=record(rows[v],node,arrival,start)
        heapq.heappush(port,leave);index+=1
        if index<len(route):
            dest=route[index][0];serial+=1;enqueue(queue,now,leave+(0 if loc==dest else travel[loc,dest]),serial,v,index)
    return dict(zip(ids,rows))

cpdef dict old_stats(tuple old_orders,dict before,dict after):
    cdef dict bl=before['latest'],al=after['latest']
    cdef list pushes=[],losses=[],positive=[]
    cdef double due,b,a,push,loss,slack,oldbuf,newbuf,maxpush=0.,minslack=0.,maxtardy=0.,tardy
    cdef int n=len(old_orders),i,tight=0,late=0
    cdef object order
    cdef tuple pair
    for i in range(n):
        pair=old_orders[i];order=pair[0];due=pair[1];b=bl[order];a=al[order]
        push=mx(0.,a-b);pushes.append(push)
        oldbuf=mx(0.,due-b);oldbuf=oldbuf if oldbuf<1800. else 1800.
        newbuf=mx(0.,due-a);newbuf=newbuf if newbuf<1800. else 1800.
        loss=mx(0.,oldbuf-newbuf);losses.append(loss)
        slack=due-a;positive.append(mx(0.,slack));tardy=mx(0.,a-due)
        if push>maxpush:maxpush=push
        if i==0 or slack<minslack:minslack=slack
        if tardy>maxtardy:maxtardy=tardy
        if slack<1800.:tight+=1
        if tardy>0.:late+=1
    return {'old_push_slots':sum(pushes)/600.,'buffer_loss_slots':sum(losses)/600.,'max_old_push_slots':maxpush/600.,'min_old_slack_slots':minslack/600.,'mean_old_positive_slack_slots':sum(positive)/n/600. if n else 0.,'tight_old_fraction':tight/n if n else 0.,'old_late_order_count':float(late),'max_old_tardiness_slots':maxtardy/600.,'_push_by_order':{}}

cdef inline double compact_record(list rows, tuple node, double arrival, double start):
    cdef double docking=node[2], unloading=node[3], loading=node[4]
    cdef double leave=start+(docking+unloading+loading)
    rows.append((leave,start-arrival,node[5],arrival))
    return leave
cpdef tuple compact(list routes,list initial,list ids,double now,list caps,dict travel):
    cdef int n=len(routes),v,index,dest,origin,serial=0,mode,loc
    cdef double arrival,start,leave,departure
    cdef list queue=[],rows=[[] for _ in range(n)],port,route
    cdef dict ports={}
    cdef tuple cur,info,node,event
    # Modes: 1 ongoing current, 2 waiting current, 3 completed current, 4 in transit
    for v in range(n):
        info=initial[v]; mode=info[0]
        if mode!=1:continue
        cur=info[1];arrival=info[2];start=info[3];loc=cur[0]
        leave=compact_record(rows[v],cur,arrival,start)
        if leave<now:raise ValueError('inconsistent service snapshot')
        if loc not in ports:ports[loc]=[now]*caps[loc]
        port=ports[loc];port[port.index(now)]=leave
        route=routes[v]
        if route:
            dest=route[0][0];serial+=1;enqueue(queue,now,leave+(0 if loc==dest else travel[loc,dest]),serial,v,0)
    for port in ports.values():heapq.heapify(port)
    for v in range(n):
        info=initial[v];mode=info[0];route=routes[v]
        if mode==2:
            serial+=1;enqueue(queue,now,info[2],serial,v,-1)
        elif mode==3 or mode==4:
            if route:
                origin=info[4];dest=route[0][0];departure=info[5]
                serial+=1;enqueue(queue,now,departure+(0 if origin==dest else travel[origin,dest]),serial,v,0)
    while queue:
        event=heapq.heappop(queue);arrival=event[1];v=event[3];index=event[4];route=routes[v]
        node=initial[v][1] if index==-1 else route[index];loc=node[0]
        if loc not in ports:ports[loc]=[now]*caps[loc]
        port=ports[loc];start=mx(arrival,heapq.heappop(port));leave=compact_record(rows[v],node,arrival,start)
        heapq.heappush(port,leave);index+=1
        if index<len(route):
            dest=route[index][0];serial+=1;enqueue(queue,now,leave+(0 if loc==dest else travel[loc,dest]),serial,v,index)
    return rows,ids

cpdef tuple account(list rows,list ids,dict delivered,tuple meta):
    cdef dict completion=delivered.copy(),latest={},due={},brief={}
    cdef list route,small
    cdef tuple row,entry
    cdef object item,order
    cdef double waiting=0.,arrival,tardiness=0.,d
    cdef int v,i,n
    for v in range(len(rows)):
        route=rows[v];n=len(route);small=[None]*n
        for i in range(n):
            row=route[i];waiting+=row[1];arrival=row[3]
            for item in row[2]:completion[item]=arrival
            if i<2 or i==n-1:small[i]={'leave':row[0]}
        brief[ids[v]]=small
    for entry in meta:
        item=entry[0];order=entry[1];d=entry[2];arrival=completion[item]
        if order not in latest or arrival>latest[order]:latest[order]=arrival
        due[order]=d
    # preserve Python 3.13 sum() semantics for floating-point tardiness
    return completion,latest,sum([max(0,t-due[o]) for o,t in latest.items()]),waiting,brief
