// NEW10 F4: evaluate all pickup/delivery pairs in one native call per group.
// The graph is read once. Each call owns its scratch data and never stores fitness.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#if defined(F4_BLOCKING) && !(defined(F4_OCCUPANCY) && defined(F4_GAP_CHECK))
#error "F4_BLOCKING requires F4_OCCUPANCY and F4_GAP_CHECK"
#endif
static_assert(sizeof(double)==8 && std::numeric_limits<double>::is_iec559);
#include <stdexcept>
#include <tuple>
#include <vector>
#include <numeric>
namespace py=pybind11;
using namespace std;
using Row=array<double,13>;
using Op=pair<int,double>;
using NodeIn=tuple<int,double,double,vector<int>>; // location, delivery qty, pickup qty, original orders
using Start=tuple<int,int,double,double,double,int,double,double,double,int>; // mode, current index, arr,start,depart,origin,initial,after current,peak,locked
using Order=array<double,4>; // due, before latest (-1 for new), delivered part, old flag
#ifdef F4_PROFILE
struct NativeProfile {
 double total_s=0, setup_s=0, base_simulation_s=0, full_simulation_s=0;
 double prefix_s=0, segments_init_s=0, segments_evaluation_s=0;
 double trial_route_s=0, unchanged_others_s=0, unchanged_others_exclusive_s=0;
 double record_in_unchanged_s=0, distance_s=0, feature_s=0;
 double capacity_check_s=0, lifo_check_s=0, port_independence_s=0;
 double route_coalescing_s=0, route_build_exclusive_s=0, route_growth_s=0;
 double score_s=0, winner_s=0, heap_push_s=0, heap_pop_s=0;
 double port_select_s=0, record_s=0, simulation_residual_s=0;
 long long examined_candidates=0, feasible_candidates=0, accelerated_candidates=0;
 long long quick_disabled_independent=0, quick_disabled_short_route=0;
 long long quick_disabled_same_factory=0, quick_disabled_other=0;
 long long reuse_attempts=0, reuse_successes=0, unchanged_others_failures=0;
 long long full_simulation_calls=0, heap_pushes=0, heap_pops=0;
 long long total_route_nodes_scanned=0, total_feature_elements_scanned=0;
 long long unchanged_route_nodes_scanned=0;
 long long factories_exceeding_capacity=0, actual_port_wait_events=0;
 long long nodes_reallocations=0, route_reallocations=0, route_nodes_copied=0;
 long long route_coalescing_ops=0, route_growth_events=0;
 py::dict as_dict() const {
   py::dict d;
#define F4_PROFILE_FIELD(x) d[#x]=x
   F4_PROFILE_FIELD(total_s); F4_PROFILE_FIELD(setup_s);
   F4_PROFILE_FIELD(base_simulation_s); F4_PROFILE_FIELD(full_simulation_s);
   F4_PROFILE_FIELD(prefix_s); F4_PROFILE_FIELD(segments_init_s);
   F4_PROFILE_FIELD(segments_evaluation_s); F4_PROFILE_FIELD(trial_route_s);
   F4_PROFILE_FIELD(unchanged_others_s); F4_PROFILE_FIELD(unchanged_others_exclusive_s);
   F4_PROFILE_FIELD(record_in_unchanged_s); F4_PROFILE_FIELD(distance_s);
   F4_PROFILE_FIELD(capacity_check_s); F4_PROFILE_FIELD(lifo_check_s);
   F4_PROFILE_FIELD(port_independence_s); F4_PROFILE_FIELD(route_coalescing_s);
   F4_PROFILE_FIELD(route_build_exclusive_s); F4_PROFILE_FIELD(route_growth_s);
   F4_PROFILE_FIELD(feature_s); F4_PROFILE_FIELD(score_s); F4_PROFILE_FIELD(winner_s);
   F4_PROFILE_FIELD(heap_push_s); F4_PROFILE_FIELD(heap_pop_s);
   F4_PROFILE_FIELD(port_select_s); F4_PROFILE_FIELD(record_s);
   F4_PROFILE_FIELD(simulation_residual_s);
   F4_PROFILE_FIELD(examined_candidates); F4_PROFILE_FIELD(feasible_candidates);
   F4_PROFILE_FIELD(accelerated_candidates); F4_PROFILE_FIELD(quick_disabled_independent);
   F4_PROFILE_FIELD(quick_disabled_short_route); F4_PROFILE_FIELD(quick_disabled_same_factory);
   F4_PROFILE_FIELD(quick_disabled_other); F4_PROFILE_FIELD(reuse_attempts);
   F4_PROFILE_FIELD(reuse_successes); F4_PROFILE_FIELD(unchanged_others_failures);
   F4_PROFILE_FIELD(full_simulation_calls); F4_PROFILE_FIELD(heap_pushes);
   F4_PROFILE_FIELD(heap_pops); F4_PROFILE_FIELD(total_route_nodes_scanned);
   F4_PROFILE_FIELD(total_feature_elements_scanned); F4_PROFILE_FIELD(factories_exceeding_capacity);
   F4_PROFILE_FIELD(unchanged_route_nodes_scanned);
   F4_PROFILE_FIELD(actual_port_wait_events); F4_PROFILE_FIELD(nodes_reallocations);
   F4_PROFILE_FIELD(route_reallocations); F4_PROFILE_FIELD(route_nodes_copied);
   F4_PROFILE_FIELD(route_coalescing_ops); F4_PROFILE_FIELD(route_growth_events);
#undef F4_PROFILE_FIELD
   return d;
 }
};
#endif
struct Node {int loc; double unload,load,service; vector<int> orders;};
#ifdef F4_CAPTURE
struct CandidateRecord {int vehicle,pickup,delivery;bool accelerated;Row features;double score;};
#endif
struct Event {double key,arr; int serial,v,i;};
struct Later {
 bool operator()(const Event &a,const Event &b)const{
   if(a.key!=b.key)return a.key>b.key;
   if(a.arr!=b.arr)return a.arr>b.arr;
   return a.serial>b.serial;
 }
};
static void require(bool ok,const char* msg){if(!ok)throw runtime_error(msg);}
struct Score {
 const vector<Op>& code;
 long long divs=0,sat=0;
 double clampValue(double x){
   require(isfinite(x),"nonfinite F4 score");
   if(abs(x)>1e12){++sat;return copysign(1e12,x);}
   return x;
 }
 double operator()(Row x,double cap){
   x[0]/=10; for(int k=1;k<4;k++)x[k]/=600;
   x[4]/=cap; x[11]/=10;
   for(double& y:x)y=clampValue(y);
   double stack[512];int j=0;
   for(auto [op,z]:code){
     if(op>=0){stack[j++]=x[op]; continue;}
     if(op==-1){stack[j++]=clampValue(z);continue;}
     double b=stack[--j],a=stack[j-1];
     if(op==-2)a+=b;
     else if(op==-3)a-=b;
     else if(op==-4)a*=b;
     else if(abs(b)<=1e-9)++divs;
     else a/=b;
     stack[j-1]=clampValue(a);
   }
   return stack[0];
 }
};
struct Graph {
 bool force_full=false; long long accelerated=0;
#ifdef F4_CAPTURE
 bool capture_candidates=false;
 vector<CandidateRecord> candidate_records;
#endif
#ifdef F4_PROFILE
 NativeProfile last_profile;
#endif
 vector<int> caps,base;
 vector<double> travel,dist;
 int m;
 Graph(vector<int> ports,vector<double> t,vector<double> d):caps(move(ports)),travel(move(t)),dist(move(d)),m((int)caps.size()){
   require(m>0 && m<=10000 && travel.size()==size_t(m)*m && dist.size()==travel.size(),"bad matrix");
   base.push_back(0);
   for(int c:caps){require(c>0 && c<=10000,"port capacity");base.push_back(base.back()+c);}
 }
 py::tuple batch(double now,double cap,const vector<NodeIn>& input,const vector<Start>& init,
      vector<vector<int>> routes,const vector<Order>& orders,const vector<Op>& code,
      double beforeDist,double beforeWait,int pk,int dl){
#ifdef F4_CAPTURE
   candidate_records.clear();
#endif
   const int n=int(routes.size()),k=int(orders.size());
#ifdef F4_PROFILE
   using ProfileClock=chrono::steady_clock;
   NativeProfile profile;
   const auto profile_start=ProfileClock::now();
#endif
   require(n>0&&n==int(init.size())&&k>0&&cap>0,"empty batch");
   int level=0;
   require(code.size()<=511,"oversized tree");
   for(auto [op,x]:code){
     require(op>=-5&&op<13,"invalid operation");
     if(op>=-1)++level;else require(--level>=1,"invalid postfix expression");
   }
   require(level==1,"invalid tree");
   vector<Node> nodes;nodes.reserve(input.size()+4);
   for(auto &[f,u,l,ids]:input){
      require(f>=0&&f<m,"bad location");for(int o:ids)require(o>=0&&o<k,"bad order");
      nodes.push_back({f,u,l,1800.+u*240.+l*240.,ids});
   }
   const int N=int(nodes.size());
   require(pk>=0&&dl>=0&&pk<N&&dl<N,"bad insertion");
   vector<int> origin(n),mode(n),cur(n);
   for(int v=0;v<n;v++){
     mode[v]=get<0>(init[v]);cur[v]=get<1>(init[v]);origin[v]=get<5>(init[v]);
     require(origin[v]>=0&&origin[v]<m && mode[v]>=1&&mode[v]<=4,"bad start");
     if(mode[v]<3)require(cur[v]>=0&&cur[v]<N,"bad current");
     for(int z:routes[v])require(z>=0&&z<N,"bad visit");
   }
   const double qty=nodes[pk].load;
   auto current=vector<double>(k),latest=vector<double>(k),tails=vector<double>(n);
   int nold=0;double tard0=0;
   for(int o=0;o<k;o++){
      current[o]=orders[o][2];nold+=int(orders[o][3]);
      tard0+=max(0.,orders[o][1]-orders[o][0]);
   }
   vector<double> ports(base.back());vector<Event> queue;queue.reserve(n+1);
   vector<int> trial;
   vector<int> count(m),used(m,-1);
#ifdef F4_EXACT_DISTINCT
   const int insertion_pickup_factory=nodes[pk].loc;
   const int insertion_delivery_factory=nodes[dl].loc;
   const bool exact_distinct_needed=!force_full && insertion_pickup_factory!=insertion_delivery_factory &&
      any_of(routes.begin(),routes.end(),[](const vector<int>& route){return route.size()>=24;});
   vector<vector<unsigned char>> seen_factory;
   if(exact_distinct_needed)seen_factory.assign(n,vector<unsigned char>(m));
#endif
   auto note=[&](int v,int idx){int f=nodes[idx].loc;if(used[f]!=v){used[f]=v;count[f]++;}
#ifdef F4_EXACT_DISTINCT
      if(exact_distinct_needed)seen_factory[v][f]=1;
#endif
   };
   for(int v=0;v<n;v++){
     if(mode[v]<3)note(v,cur[v]);
     for(int z:routes[v])note(v,z);
   }
   // No queue can form if each visiting vehicle has a port, including the new stops.
#ifdef F4_EXACT_DISTINCT
   const vector<int> existing_vehicle_count=exact_distinct_needed?count:vector<int>{};
#endif
   count[nodes[pk].loc]++;count[nodes[dl].loc]++;
   bool independent=true;
#ifdef F4_PROFILE
   const auto port_independence_start=ProfileClock::now();
#endif
   for(int i=0;i<m;i++)if(count[i]>caps[i])independent=false;
#ifdef F4_PROFILE
   profile.port_independence_s+=chrono::duration<double>(ProfileClock::now()-port_independence_start).count();
   for(int i=0;i<m;i++)if(count[i]>caps[i])++profile.factories_exceeding_capacity;
#endif
   Score score{code};

   auto push=[&](int id){
     const auto &b=nodes[id];
     if(!trial.empty()){
        const auto &a=nodes[trial.back()];
        if(a.loc==b.loc && !(a.load>0 && b.unload>0)){
#ifdef F4_PROFILE
           const auto coalesce_start=ProfileClock::now();
#endif
           Node z{a.loc,a.unload+b.unload,a.load+b.load,a.service+b.service-1800.,a.orders};
           z.orders.insert(z.orders.end(),b.orders.begin(),b.orders.end());
           trial.back()=int(nodes.size());nodes.push_back(move(z));
#ifdef F4_PROFILE
           profile.route_coalescing_s+=chrono::duration<double>(ProfileClock::now()-coalesce_start).count();
           ++profile.route_coalescing_ops;
#endif
           return;
        }
     }
#ifdef F4_PROFILE
     const bool grows=trial.size()==trial.capacity();
     const auto growth_start=grows?ProfileClock::now():ProfileClock::time_point{};
#endif
     trial.push_back(id);
#ifdef F4_PROFILE
     if(grows){profile.route_growth_s+=chrono::duration<double>(ProfileClock::now()-growth_start).count();++profile.route_growth_events;}
#endif
   };
   // Record the unmodified FCFS schedule once per group. A changed route can
   // reuse other arrivals only if it cannot change any other port assignment.
   struct Booking{int v;double start,end;};
#ifdef F4_BLOCKING
   struct Own{int f;double claim,start,end;};   // claim = place in the port queue
   struct Waiting{int v;double from,to;};
   vector<vector<Own>> own(n);                 // index = stop index in the base route
   vector<vector<Waiting>> waits(m);
#endif
   struct Delivery{int v,o;double arr;};
   vector<vector<Booking>> busy(m);
   vector<Delivery> drops;
   vector<char> queued(m);
   vector<double> futureWait(n);
   bool collecting=true;
   double wait=0;
   auto record=[&](int v,const Node& z,double arr,double start){
#ifdef F4_PROFILE
     const auto record_start=ProfileClock::now();
#endif
     if(collecting){
       const bool iscurrent=mode[v]<3 && &z==&nodes[cur[v]];
       if(!iscurrent)futureWait[v]+=start-arr;
       if(start>max(now,arr)){
          queued[z.loc]=true;
#ifdef F4_PROFILE
          ++profile.actual_port_wait_events;
#endif
       }
       busy[z.loc].push_back({v,start,start+z.service});
#ifdef F4_BLOCKING
       if(!iscurrent)own[v].push_back({z.loc,max(now,arr),start,start+z.service});
       if(start>max(now,arr))waits[z.loc].push_back({v,max(now,arr),start});
#endif
       for(int o:z.orders)drops.push_back({iscurrent?-1:v,o,arr});
     }
     for(int o:z.orders)latest[o]=max(latest[o],arr);
     wait+=start-arr;
#ifdef F4_PROFILE
     profile.total_feature_elements_scanned+=z.orders.size();
     profile.record_s+=chrono::duration<double>(ProfileClock::now()-record_start).count();
#endif
     return tails[v]=start+z.service;
   };
   auto simulation=[&](){
#ifdef F4_PROFILE
     const auto simulation_start=ProfileClock::now();
     const double heap_push_before=profile.heap_push_s,heap_pop_before=profile.heap_pop_s;
     const double port_before=profile.port_select_s,record_before=profile.record_s;
     ++profile.full_simulation_calls;
#endif
     wait=0;latest=current;
     if(independent){
       for(int v=0;v<n;v++){
          double t=get<4>(init[v]);int loc=origin[v];
          if(mode[v]<3){
             const Node &z=nodes[cur[v]];double a=get<2>(init[v]);
             t=record(v,z,a,mode[v]==1?get<3>(init[v]):max(now,a));loc=z.loc;
          }
          for(int idx:routes[v]){
             const Node &z=nodes[idx];double a=t+travel[loc*m+z.loc];
             t=record(v,z,a,max(now,a));loc=z.loc;
          }
       }
#ifdef F4_PROFILE
       const double elapsed=chrono::duration<double>(ProfileClock::now()-simulation_start).count();
       profile.full_simulation_s+=elapsed;
       profile.simulation_residual_s+=max(0.,elapsed-(profile.record_s-record_before));
#endif
       return;
     }
     int serial=0;fill(ports.begin(),ports.end(),now);
     auto enqueue=[&](int v,int i,double a){
        queue.push_back({max(now,a),a,++serial,v,i});
#ifdef F4_PROFILE
        const auto heap_start=ProfileClock::now();
#endif
        push_heap(queue.begin(),queue.end(),Later{});
#ifdef F4_PROFILE
        profile.heap_push_s+=chrono::duration<double>(ProfileClock::now()-heap_start).count();
        ++profile.heap_pushes;
#endif
     };
     auto next=[&](int v,int i,int f,double depart){
        if(i<int(routes[v].size()))enqueue(v,i,depart+travel[f*m+nodes[routes[v][i]].loc]);
     };
     for(int v=0;v<n;v++)if(mode[v]==1){
        const Node &z=nodes[cur[v]];int f=z.loc;
        double t=record(v,z,get<2>(init[v]),get<3>(init[v]));
        auto end=ports.begin()+base[f+1];
#ifdef F4_PROFILE
        const auto port_start=ProfileClock::now();
#endif
        auto available=find(ports.begin()+base[f],end,now);
#ifdef F4_PROFILE
        profile.port_select_s+=chrono::duration<double>(ProfileClock::now()-port_start).count();
#endif
        require(available!=end && t>=now,"invalid ongoing service");
        *available=t;next(v,0,f,t);
     }
     for(int v=0;v<n;v++){
        if(mode[v]==2)enqueue(v,-1,get<2>(init[v]));
        else if(mode[v]>2)next(v,0,origin[v],get<4>(init[v]));
     }
     while(!queue.empty()){
#ifdef F4_PROFILE
        const auto heap_start=ProfileClock::now();
#endif
        pop_heap(queue.begin(),queue.end(),Later{});Event e=queue.back();queue.pop_back();
#ifdef F4_PROFILE
        profile.heap_pop_s+=chrono::duration<double>(ProfileClock::now()-heap_start).count();
        ++profile.heap_pops;
#endif
        const Node &z=nodes[e.i==-1?cur[e.v]:routes[e.v][e.i]];int f=z.loc;
#ifdef F4_PROFILE
        const auto port_start=ProfileClock::now();
#endif
        auto available=min_element(ports.begin()+base[f],ports.begin()+base[f+1]);
#ifdef F4_PROFILE
        profile.port_select_s+=chrono::duration<double>(ProfileClock::now()-port_start).count();
#endif
        *available=record(e.v,z,e.arr,max(e.arr,*available));next(e.v,e.i+1,f,*available);
     }
#ifdef F4_PROFILE
     const double elapsed=chrono::duration<double>(ProfileClock::now()-simulation_start).count();
     profile.full_simulation_s+=elapsed;
     profile.simulation_residual_s+=max(0.,elapsed-(profile.heap_push_s-heap_push_before)-
         (profile.heap_pop_s-heap_pop_before)-(profile.port_select_s-port_before)-(profile.record_s-record_before));
#endif
   };
#ifdef F4_PROFILE
   profile.setup_s=chrono::duration<double>(ProfileClock::now()-profile_start).count();
#endif
   simulation();
#ifdef F4_PROFILE
   profile.base_simulation_s=profile.full_simulation_s;
#endif
   collecting=false;
   require(wait==beforeWait,"base waiting mismatch");
   for(int o=0;o<k;o++)require(latest[o]==orders[o][1],"base arrival mismatch");
   vector<double> fixed(k),departure(n);
   for(int v=0;v<n;v++){
      departure[v]=get<4>(init[v]);
      if(mode[v]<3){
         require(!busy[nodes[cur[v]].loc].empty(),"no current occupancy");
         for(const auto& b:busy[nodes[cur[v]].loc])if(b.v==v){departure[v]=b.end;break;}
      }
   }
#ifdef F4_OCCUPANCY
   // full[f]: disjoint half-open ranges in which vehicles other than v already hold
   // every port of f. With reuse, a visit of v waits if and only if it meets one.
   vector<vector<pair<double,int>>> marks(m);          // (time, +1/-1), per other vehicle
   vector<vector<int>> owner(m);
   vector<vector<pair<double,double>>> full(m);
   vector<int> fullFor(m,-1);
   bool marksBuilt=false;
   auto fullRanges=[&](int f,int v)->const vector<pair<double,double>>&{
      if(!marksBuilt){
         marksBuilt=true;
         struct Mark{double t;int d,v;};
         for(int g=0;g<m;g++){
            vector<Mark> all;all.reserve(busy[g].size()*2);
            for(const auto& b:busy[g]){all.push_back({b.start,1,b.v});all.push_back({b.end,-1,b.v});}
            sort(all.begin(),all.end(),[](const Mark&a,const Mark&b){return a.t<b.t;});
            for(const auto& a:all){marks[g].push_back({a.t,a.d});owner[g].push_back(a.v);}
         }
      }
      if(fullFor[f]!=v){
         fullFor[f]=v;full[f].clear();
         int held=0;bool on=false;double open=0;
         const size_t size=marks[f].size();
         for(size_t i=0;i<size;){
            const double t=marks[f][i].first;
            for(;i<size && marks[f][i].first==t;++i)if(owner[f][i]!=v)held+=marks[f][i].second;
            if(!on && held>=caps[f]){open=t;on=true;}
            else if(on && held<caps[f]){full[f].push_back({open,t});on=false;}
         }
      }
      return full[f];
   };
   auto portsTaken=[&](int f,int v,double start,double service){
      const auto& F=fullRanges(f,v);
      auto it=upper_bound(F.begin(),F.end(),start,[](double x,const pair<double,double>& r){return x<r.second;});
      return it!=F.end() && it->first<start+service;
   };
#endif
#ifdef F4_BLOCKING
   // Another vehicle can be waiting partly because v holds a port. A trial route leaves
   // that wait unchanged only if v still arrives strictly before the waiting vehicle
   // (equal arrival times are decided by event order) and holds the port until hi.
   struct Need{int j,f;double from,hi;bool waited;};
   vector<vector<Need>> needs(n);
   for(int v=0;v<n;v++){
      require(own[v].size()==routes[v].size(),"base booking count");
      for(int j=0;j<int(own[v].size());++j){
         const Own& o=own[v][j];
         for(const auto& w:waits[o.f])if(w.v!=v){
            const double lo=max(o.claim,w.from),hi=min(o.end,w.to);
            if(lo<hi)needs[v].push_back({j,o.f,w.from,hi,o.claim<o.start});
         }
      }
   }
#endif
#ifdef F4_BLOCKING
   vector<char> unmet;
   // Does another vehicle start service at f in [from,to)?
   auto startsWithin=[&](int f,int v,double from,double to){
      auto i=lower_bound(marks[f].begin(),marks[f].end(),make_pair(from,-2))-marks[f].begin();
      for(;i<int(marks[f].size()) && marks[f][i].first<to;++i)
         if(marks[f][i].second>0 && owner[f][i]!=v)return true;
      return false;
   };
   auto unchanged_others=[&](int v){
      latest=fixed;wait=beforeWait-futureWait[v];
      int f=origin[v];double t=departure[v];
      const auto& need=needs[v];unmet.assign(need.size(),1);
      bool same=true;size_t i=0;                 // `trial` holds the base route here
      for(int id:routes[v]){
#ifdef F4_PROFILE
         ++profile.unchanged_route_nodes_scanned;
         ++profile.total_route_nodes_scanned;
#endif
         const Node& z=nodes[id];
         const double a=t+travel[f*m+z.loc];f=z.loc;
         double start=max(now,a);
         same=same && i<trial.size() && trial[i]==id;
         if(same)start=own[v][i].start;          // untouched prefix, own waits included
         else if(!independent){
            const auto& F=fullRanges(f,v);
            auto it=upper_bound(F.begin(),F.end(),start,[](double x,const pair<double,double>& r){return x<r.second;});
            if(it!=F.end() && it->first<=start){ // v itself has to wait here
               if(startsWithin(f,v,start,it->second))return false;
               start=it->second;
            }
            if(portsTaken(f,v,start,z.service))return false;
         }
         for(size_t c=0;c<need.size();++c)
            if(unmet[c] && (same ? int(i)==need[c].j
                  : !need[c].waited && need[c].f==f && start<need[c].from && start+z.service>=need[c].hi))unmet[c]=0;
         t=record(v,z,a,start);++i;
      }
      for(char u:unmet)if(u)return false;
      return true;
   };
#else
   auto unchanged_others=[&](int v){
      latest=fixed;wait=beforeWait-futureWait[v];
      int f=origin[v];double t=departure[v];
      for(int id:routes[v]){
#ifdef F4_PROFILE
         ++profile.unchanged_route_nodes_scanned;
         ++profile.total_route_nodes_scanned;
#endif
         const Node& z=nodes[id];
         double a=t+travel[f*m+z.loc];f=z.loc;
         double start=max(now,a);
#ifdef F4_OCCUPANCY
         if(!independent && portsTaken(f,v,start,z.service))return false;
#else
         if(!independent && int(busy[f].size())>=caps[f]){
           int overlap=0;
           for(const auto &b:busy[f]){
              if(b.v!=v && b.end>start && b.start<start+z.service && ++overlap>=caps[f])return false;
           }
         }
#endif
         t=record(v,z,a,start);
      }
      return true;
   };
#endif
   vector<double> prefix(n+1);vector<vector<double>> edges(n);
#ifdef F4_PROFILE
   const auto prefix_start=ProfileClock::now();
#endif
   for(int v=0;v<n;v++){
      int from=origin[v];double d=prefix[v];
      for(int z:routes[v]){int f=nodes[z].loc;double e=dist[from*m+f];d+=e;edges[v].push_back(e);from=f;
#ifdef F4_PROFILE
         ++profile.total_route_nodes_scanned;
#endif
      }
      prefix[v+1]=d;
   }
#ifdef F4_PROFILE
   profile.prefix_s=chrono::duration<double>(ProfileClock::now()-prefix_start).count();
#endif
   require(prefix[n]==beforeDist,"distance order mismatch");
   py::list winners;
   long long lifo=0,capacity=0,feasible=0;
   Row globalMin{},globalMax{};array<long long,13> zeros{};
   for(int v=0;v<n;v++){
      vector<int> old;old.swap(routes[v]);int L=int(old.size());
#ifdef F4_PROFILE
      profile.total_route_nodes_scanned+=L;
#endif
#ifdef F4_EXACT_DISTINCT
      bool candidate_independent=true;
      if(exact_distinct_needed && L>=24){
      const int pickup_factory=nodes[pk].loc,delivery_factory=nodes[dl].loc;
      const int added_pickup=seen_factory[v][pickup_factory]?0:1;
      const int added_delivery=(delivery_factory==pickup_factory || seen_factory[v][delivery_factory])?0:1;
#ifdef F4_PROFILE
      const auto candidate_independence_start=ProfileClock::now();
#endif
      for(int f=0;f<m;f++)if(existing_vehicle_count[f]+
          ((f==pickup_factory)?added_pickup:0)+((f==delivery_factory)?added_delivery:0)>caps[f]){
         candidate_independent=false;break;
      }
#ifdef F4_PROFILE
      profile.port_independence_s+=chrono::duration<double>(ProfileClock::now()-candidate_independence_start).count();
#endif
      }
#endif
      bool reuse=!queued[nodes[pk].loc] && !queued[nodes[dl].loc];
      for(int z:old)if(queued[nodes[z].loc])reuse=false;
#ifdef F4_BLOCKING
      reuse=true;                              // decided per candidate
#endif
      if(reuse){
         fixed=current;
         for(const auto& a:drops)if(a.v!=v)fixed[a.o]=max(fixed[a.o],a.arr);
      }
      double cap0=get<7>(init[v]),peak=get<8>(init[v]);
      vector<double> load(L+1);load[0]=cap0;
      for(int i=0;i<L;i++){
         auto &z=nodes[old[i]];load[i+1]=load[i]-z.unload+z.load;
         peak=max(peak,load[i+1]);
      }
      require(load[L]==0 && peak<=cap,"unbalanced input plan");
      long long nv=0;double best=0,tail=0,km=0,newload=0;
      int bp=-1,bd=-1,stops=0;
      Row bestrow{},lo{},hi{};
#ifdef F4_PROFILE
      const auto segments_init_start=ProfileClock::now();
#endif
      #include "segments.inc"
#ifdef F4_PROFILE
      profile.segments_init_s+=chrono::duration<double>(ProfileClock::now()-segments_init_start).count();
#endif
      for(int p=get<9>(init[v]);p<=L;p++){
        double top=load[p];
#ifdef F4_PROFILE
         const auto capacity_start=ProfileClock::now();
#endif
         const bool top_over_capacity=top+qty>cap;
#ifdef F4_PROFILE
         profile.capacity_check_s+=chrono::duration<double>(ProfileClock::now()-capacity_start).count();
#endif
         if(top_over_capacity){capacity+=L-p+1;
#ifdef F4_PROFILE
            profile.examined_candidates+=L-p+1;
#endif
            continue;}
        if(quick)beginP(p);
        for(int q=p;q<=L;q++){
          // With positive item weights, popping below the prefix removes a protected item.
          // Ending at its original load without crossing it restores exactly that stack.
          if(q>p){
#ifdef F4_PROFILE
             const auto lifo_start=ProfileClock::now();
#endif
             const bool below_prefix=load[q-1]-nodes[old[q-1]].unload<load[p];
#ifdef F4_PROFILE
             profile.lifo_check_s+=chrono::duration<double>(ProfileClock::now()-lifo_start).count();
#endif
             if(below_prefix){lifo+=L-q+1;
#ifdef F4_PROFILE
                profile.examined_candidates+=L-q+1;
#endif
                break;}
#ifdef F4_PROFILE
             const auto capacity_start=ProfileClock::now();
#endif
             const bool q_over_capacity=load[q]+qty>cap;
#ifdef F4_PROFILE
             profile.capacity_check_s+=chrono::duration<double>(ProfileClock::now()-capacity_start).count();
#endif
             if(q_over_capacity){capacity+=L-q+1;
#ifdef F4_PROFILE
                profile.examined_candidates+=L-q+1;
#endif
                break;}
             top=max(top,load[q]);
             if(quick)advanceQ(p,q-1);
          }
#ifdef F4_PROFILE
          const auto lifo_start=ProfileClock::now();
#endif
          const bool wrong_load=load[q]!=load[p];
#ifdef F4_PROFILE
          profile.lifo_check_s+=chrono::duration<double>(ProfileClock::now()-lifo_start).count();
#endif
          if(wrong_load){++lifo;
#ifdef F4_PROFILE
             ++profile.examined_candidates;
#endif
             continue;}
          Row x;
          double candidateTail,routeKm;
          int stopCount;
          const bool used_segments=quick && (!need_gap || gapFree(p,q));
          if(used_segments){
 #ifdef F4_PROFILE
             const auto segment_start=ProfileClock::now();
 #endif
             x=segments(p,q,top,candidateTail,routeKm,stopCount);++accelerated;
#ifdef F4_PROFILE
             profile.segments_evaluation_s+=chrono::duration<double>(ProfileClock::now()-segment_start).count();
             ++profile.accelerated_candidates;
#endif
          }else{
#ifdef F4_PROFILE
          const auto trial_start=ProfileClock::now();
#endif
          const size_t node_capacity=nodes.capacity(),route_capacity=trial.capacity();
          nodes.resize(N);trial.clear();
          for(int i=0;i<=L;i++){
            if(i==p)push(pk);
            if(i==q)push(dl);
            if(i<L)push(old[i]);
          }
#ifdef F4_PROFILE
          profile.trial_route_s+=chrono::duration<double>(ProfileClock::now()-trial_start).count();
          profile.route_nodes_copied+=L;
          if(nodes.capacity()!=node_capacity)++profile.nodes_reallocations;
          if(trial.capacity()!=route_capacity)++profile.route_reallocations;
#endif
          routes[v].swap(trial);
          const bool reusable=reuse;
          bool keep_schedule=reusable;
          if(reusable){
#ifdef F4_PROFILE
             ++profile.reuse_attempts;
             const auto unchanged_start=ProfileClock::now();
             const double record_before=profile.record_s;
#endif
             keep_schedule=unchanged_others(v);
#ifdef F4_PROFILE
             const double unchanged_elapsed=chrono::duration<double>(ProfileClock::now()-unchanged_start).count();
             const double nested_record=profile.record_s-record_before;
             profile.unchanged_others_s+=unchanged_elapsed;
             profile.unchanged_others_exclusive_s+=max(0.,unchanged_elapsed-nested_record);
             profile.record_in_unchanged_s+=nested_record;
             if(!keep_schedule)++profile.unchanged_others_failures;
#endif
          }
          if(keep_schedule){
#ifdef F4_PROFILE
             ++profile.reuse_successes;
#endif
          }else simulation();
#ifdef F4_PROFILE
          const auto distance_start=ProfileClock::now();
#endif
          double d=prefix[v];routeKm=0.;int f=origin[v];
          for(int z:routes[v]){int to=nodes[z].loc;double e=dist[f*m+to];routeKm+=e;d+=e;f=to;
#ifdef F4_PROFILE
             ++profile.total_route_nodes_scanned;
#endif
          }
          for(int w=v+1;w<n;w++)for(double e:edges[w]){d+=e;
#ifdef F4_PROFILE
             ++profile.total_route_nodes_scanned;
#endif
          }
#ifdef F4_PROFILE
          profile.distance_s+=chrono::duration<double>(ProfileClock::now()-distance_start).count();
          const auto feature_start=ProfileClock::now();
#endif
          double tard=0,pushsum=0,loss=0,pushmax=0,slackmin=0,slackpos=0,maxtardy=0;
          int tight=0,late=0;bool first=true;
          for(int o=0;o<k;o++){
            double a=latest[o],b=orders[o][1],due=orders[o][0];
            require(a>=0,"missing projected delivery");
            double slack=due-a;
            tard+=max(0.,-slack);
            if(!orders[o][3])continue;
            double diff=max(0.,a-b);pushsum+=diff;pushmax=max(pushmax,diff);
            loss+=max(0.,clamp(due-b,0.,1800.)-clamp(slack,0.,1800.));
            if(first||slack<slackmin)slackmin=slack;
            first=false;slackpos+=max(0.,slack);maxtardy=max(maxtardy,-slack);
            tight+=slack<1800.;late+=slack<0.;
          }
          x={d-beforeDist,tard-tard0,wait-beforeWait,orders.back()[0]-latest.back(),
                 cap-max(peak,top+qty),pushsum/600.,loss/600.,pushmax/600.,slackmin/600.,
                 nold?slackpos/nold/600.:0.,nold?double(tight)/nold:0.,double(late),maxtardy/600.};
#ifdef F4_PROFILE
          profile.feature_s+=chrono::duration<double>(ProfileClock::now()-feature_start).count();
          profile.total_feature_elements_scanned+=k;
#endif
          candidateTail=max(0.,tails[v]-now);stopCount=int(routes[v].size());
          routes[v].swap(trial);
          }
#ifdef F4_PROFILE
          const auto score_start=ProfileClock::now();
#endif
          double value=score(x,cap);
#ifdef F4_CAPTURE
          if(capture_candidates)candidate_records.push_back({v,p,q+1,used_segments,x,value});
#endif
#ifdef F4_PROFILE
          profile.score_s+=chrono::duration<double>(ProfileClock::now()-score_start).count();
          const auto winner_start=ProfileClock::now();
#endif
          if(!nv || value<best){
            best=value;bp=p;bd=q+1;bestrow=x;tail=candidateTail;
            km=routeKm;newload=load[p]+qty;stops=stopCount;
          }
#ifdef F4_PROFILE
          profile.winner_s+=chrono::duration<double>(ProfileClock::now()-winner_start).count();
#endif
          for(int j=0;j<13;j++){
             if(!nv || x[j]<lo[j])lo[j]=x[j];
             if(!nv || x[j]>hi[j])hi[j]=x[j];
             if(!feasible || x[j]<globalMin[j])globalMin[j]=x[j];
             if(!feasible || x[j]>globalMax[j])globalMax[j]=x[j];
             zeros[j]+=abs(x[j])<=1e-12;
          }
          ++nv;++feasible;
#ifdef F4_PROFILE
          ++profile.examined_candidates;
          ++profile.feasible_candidates;
#endif
        }
      }
      routes[v].swap(old);
      if(nv)winners.append(py::make_tuple(v,bp,bd,bestrow,tail,km,stops,newload,nv,lo,hi));
   }
#ifdef F4_PROFILE
   profile.route_build_exclusive_s=max(0.,profile.trial_route_s-profile.route_coalescing_s-profile.route_growth_s);
#endif
 #ifdef F4_PROFILE
   profile.total_s=chrono::duration<double>(ProfileClock::now()-profile_start).count();
   last_profile=profile;
 #endif
   return py::make_tuple(winners,feasible,lifo,capacity,globalMin,globalMax,zeros,score.divs,score.sat);
 }
#ifdef F4_PROFILE
 py::dict get_last_profile()const{return last_profile.as_dict();}
#endif
#ifdef F4_CAPTURE
 py::list get_candidates()const{
   py::list out;
   for(const auto& r:candidate_records)out.append(py::make_tuple(r.vehicle,r.pickup,r.delivery,r.accelerated,r.features,r.score));
   return out;
 }
#endif
};
PYBIND11_MODULE(f4batch,m){
 auto graph=py::class_<Graph>(m,"Graph").def(py::init<vector<int>,vector<double>,vector<double>>())
     .def("batch",&Graph::batch).def_readwrite("force_full",&Graph::force_full)
     .def_readonly("accelerated",&Graph::accelerated);
#ifdef F4_PROFILE
 graph.def_property_readonly("last_profile",&Graph::get_last_profile);
#endif
#ifdef F4_CAPTURE
 graph.def_readwrite("capture_candidates",&Graph::capture_candidates)
      .def_property_readonly("candidate_records",&Graph::get_candidates);
#endif
}
