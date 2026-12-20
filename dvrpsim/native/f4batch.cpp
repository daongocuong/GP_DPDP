// NEW10 F4: evaluate all pickup/delivery pairs in one native call per group.
// The graph is read once. Each call owns its scratch data and never stores fitness.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <limits>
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
struct Node {int loc; double unload,load,service; vector<int> orders;};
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
     if(op==-1 || op==-6){stack[j++]=op==-6 ? z : clampValue(z);continue;}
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
 static bool enabled(const char* name){
   const char* value=std::getenv(name);
   return value && value[0]=='1' && value[1]=='\0';
 }
 const bool reuse_feasibility=enabled("GP2T_FAST2D_FEASIBILITY");
 const bool reuse_constants=enabled("GP2T_FAST2D_S");
 bool force_full=false; long long accelerated=0;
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
   const int n=int(routes.size()),k=int(orders.size());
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
   auto note=[&](int v,int idx){int f=nodes[idx].loc;if(used[f]!=v){used[f]=v;count[f]++;}};
   for(int v=0;v<n;v++){
     if(mode[v]<3)note(v,cur[v]);
     for(int z:routes[v])note(v,z);
   }
   // No queue can form if each visiting vehicle has a port, including the new stops.
   count[nodes[pk].loc]++;count[nodes[dl].loc]++;
   bool independent=true;
   for(int i=0;i<m;i++)if(count[i]>caps[i])independent=false;
   vector<Op> prepared;
   if(reuse_constants){
     prepared=code;
     for(auto& [op,value]:prepared)
       if(op==-1 && isfinite(value) && abs(value)<=1e12)op=-6;
   }
   Score score{reuse_constants ? prepared : code};

   auto push=[&](int id){
     const auto &b=nodes[id];
     if(!trial.empty()){
        const auto &a=nodes[trial.back()];
        if(a.loc==b.loc && !(a.load>0 && b.unload>0)){
           Node z{a.loc,a.unload+b.unload,a.load+b.load,a.service+b.service-1800.,a.orders};
           z.orders.insert(z.orders.end(),b.orders.begin(),b.orders.end());
           trial.back()=int(nodes.size());nodes.push_back(move(z));return;
        }
     }
     trial.push_back(id);
   };
   // Record the unmodified FCFS schedule once per group. A changed route can
   // reuse other arrivals only if it cannot change any other port assignment.
   struct Booking{int v;double start,end;};
   struct Delivery{int v,o;double arr;};
   vector<vector<Booking>> busy(m);
   vector<Delivery> drops;
   vector<char> queued(m);
   vector<double> futureWait(n);
   bool collecting=true;
   double wait=0;
   auto record=[&](int v,const Node& z,double arr,double start){
     if(collecting){
       const bool iscurrent=mode[v]<3 && &z==&nodes[cur[v]];
       if(!iscurrent)futureWait[v]+=start-arr;
       if(start>max(now,arr))queued[z.loc]=true;
       busy[z.loc].push_back({v,start,start+z.service});
       for(int o:z.orders)drops.push_back({iscurrent?-1:v,o,arr});
     }
     for(int o:z.orders)latest[o]=max(latest[o],arr);
     wait+=start-arr;
     return tails[v]=start+z.service;
   };
   auto simulation=[&](){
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
       return;
     }
     int serial=0;fill(ports.begin(),ports.end(),now);
     auto enqueue=[&](int v,int i,double a){
        queue.push_back({max(now,a),a,++serial,v,i});
        push_heap(queue.begin(),queue.end(),Later{});
     };
     auto next=[&](int v,int i,int f,double depart){
        if(i<int(routes[v].size()))enqueue(v,i,depart+travel[f*m+nodes[routes[v][i]].loc]);
     };
     for(int v=0;v<n;v++)if(mode[v]==1){
        const Node &z=nodes[cur[v]];int f=z.loc;
        double t=record(v,z,get<2>(init[v]),get<3>(init[v]));
        auto end=ports.begin()+base[f+1];
        auto available=find(ports.begin()+base[f],end,now);
        require(available!=end && t>=now,"invalid ongoing service");
        *available=t;next(v,0,f,t);
     }
     for(int v=0;v<n;v++){
        if(mode[v]==2)enqueue(v,-1,get<2>(init[v]));
        else if(mode[v]>2)next(v,0,origin[v],get<4>(init[v]));
     }
     while(!queue.empty()){
        pop_heap(queue.begin(),queue.end(),Later{});Event e=queue.back();queue.pop_back();
        const Node &z=nodes[e.i==-1?cur[e.v]:routes[e.v][e.i]];int f=z.loc;
        auto available=min_element(ports.begin()+base[f],ports.begin()+base[f+1]);
        *available=record(e.v,z,e.arr,max(e.arr,*available));next(e.v,e.i+1,f,*available);
     }
   };
   simulation();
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
   auto unchanged_others=[&](int v){
      latest=fixed;wait=beforeWait-futureWait[v];
      int f=origin[v];double t=departure[v];
      for(int id:routes[v]){
         const Node& z=nodes[id];
         double a=t+travel[f*m+z.loc];f=z.loc;
         double start=max(now,a);
         if(!independent && int(busy[f].size())>=caps[f]){
           int overlap=0;
           for(const auto &b:busy[f]){
              if(b.v!=v && b.end>start && b.start<start+z.service && ++overlap>=caps[f])return false;
           }
         }
         t=record(v,z,a,start);
      }
      return true;
   };
   vector<double> prefix(n+1);vector<vector<double>> edges(n);
   for(int v=0;v<n;v++){
      int from=origin[v];double d=prefix[v];
      for(int z:routes[v]){int f=nodes[z].loc;double e=dist[from*m+f];d+=e;edges[v].push_back(e);from=f;}
      prefix[v+1]=d;
   }
   require(prefix[n]==beforeDist,"distance order mismatch");
   py::list winners;
   long long lifo=0,capacity=0,feasible=0;
   Row globalMin{},globalMax{};array<long long,13> zeros{};
   for(int v=0;v<n;v++){
      vector<int> old;old.swap(routes[v]);int L=int(old.size());
      bool reuse=!queued[nodes[pk].loc] && !queued[nodes[dl].loc];
      for(int z:old)if(queued[nodes[z].loc])reuse=false;
      if(reuse){
         fixed=current;
         for(const auto& a:drops)if(a.v!=v)fixed[a.o]=max(fixed[a.o],a.arr);
      }
      double cap0=get<7>(init[v]),peak=get<8>(init[v]);
      vector<double> load(L+1);load[0]=cap0;
      vector<double> after_unload,with_group;
      if(reuse_feasibility){
         after_unload.resize(L);
         with_group.resize(L+1);
         with_group[0]=load[0]+qty;
      }
      for(int i=0;i<L;i++){
         auto &z=nodes[old[i]];load[i+1]=load[i]-z.unload+z.load;
         if(reuse_feasibility){
            after_unload[i]=load[i]-z.unload;
            with_group[i+1]=load[i+1]+qty;
         }
         peak=max(peak,load[i+1]);
      }
      require(load[L]==0 && peak<=cap,"unbalanced input plan");
      long long nv=0;double best=0,tail=0,km=0,newload=0;
      int bp=-1,bd=-1,stops=0;
      Row bestrow{},lo{},hi{};
      #include "segments.inc"
      for(int p=get<9>(init[v]);p<=L;p++){
        double top=load[p];
        if((reuse_feasibility ? with_group[p] : top+qty)>cap){capacity+=L-p+1;continue;}
        if(quick)beginP(p);
        for(int q=p;q<=L;q++){
          // With positive item weights, popping below the prefix removes a protected item.
          // Ending at its original load without crossing it restores exactly that stack.
          if(q>p){
             if((reuse_feasibility ? after_unload[q-1] : load[q-1]-nodes[old[q-1]].unload)<load[p]){lifo+=L-q+1;break;}
             if((reuse_feasibility ? with_group[q] : load[q]+qty)>cap){capacity+=L-q+1;break;}
             top=max(top,load[q]);
             if(quick)advanceQ(p,q-1);
          }
          if(load[q]!=load[p]){++lifo;continue;}
          Row x;
          double candidateTail,routeKm;
          int stopCount;
          if(quick){
             x=segments(p,q,top,candidateTail,routeKm,stopCount);++accelerated;
          }else{
          nodes.resize(N);trial.clear();
          for(int i=0;i<=L;i++){
            if(i==p)push(pk);
            if(i==q)push(dl);
            if(i<L)push(old[i]);
          }
          routes[v].swap(trial);
          if(!reuse || !unchanged_others(v))simulation();
          double d=prefix[v];routeKm=0.;int f=origin[v];
          for(int z:routes[v]){int to=nodes[z].loc;double e=dist[f*m+to];routeKm+=e;d+=e;f=to;}
          for(int w=v+1;w<n;w++)for(double e:edges[w])d+=e;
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
          candidateTail=max(0.,tails[v]-now);stopCount=int(routes[v].size());
          routes[v].swap(trial);
          }
          double value=score(x,cap);
          if(!nv || value<best){
            best=value;bp=p;bd=q+1;bestrow=x;tail=candidateTail;
            km=routeKm;newload=load[p]+qty;stops=stopCount;
          }
          for(int j=0;j<13;j++){
             if(!nv || x[j]<lo[j])lo[j]=x[j];
             if(!nv || x[j]>hi[j])hi[j]=x[j];
             if(!feasible || x[j]<globalMin[j])globalMin[j]=x[j];
             if(!feasible || x[j]>globalMax[j])globalMax[j]=x[j];
             zeros[j]+=abs(x[j])<=1e-12;
          }
          ++nv;++feasible;
        }
      }
      routes[v].swap(old);
      if(nv)winners.append(py::make_tuple(v,bp,bd,bestrow,tail,km,stops,newload,nv,lo,hi));
   }
   return py::make_tuple(winners,feasible,lifo,capacity,globalMin,globalMax,zeros,score.divs,score.sat);
 }
};
PYBIND11_MODULE(f4batch,m){
 py::class_<Graph>(m,"Graph").def(py::init<vector<int>,vector<double>,vector<double>>()).def("batch",&Graph::batch).def_readwrite("force_full",&Graph::force_full).def_readonly("accelerated",&Graph::accelerated);
}
