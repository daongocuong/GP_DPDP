// Exact isolated route evaluation. Times are integral seconds. Never change
// floating-point distance addition order. Same (p,q) enumeration as full FCFS.
struct Summary {
  double tard=0,push=0,loss=0,mx=0,minsl=1e100,pos=0;
  int tight=0,late=0;
  void add(double s,double shift) {
    double a=s-shift;
    tard+=max(0.,-a);push+=max(0.,shift);mx=max(mx,shift);
    loss+=max(0.,clamp(s,0.,1800.)-clamp(a,0.,1800.));
    minsl=min(minsl,a);pos+=max(0.,a);tight+=a<1800;late+=a<0;
  }
};
const int P=nodes[pk].loc,D=nodes[dl].loc;
#ifdef F4_EXACT_DISTINCT
bool quick=candidate_independent && L>=24 && P!=D && !force_full;
#else
bool quick=independent && L>=24 && P!=D && !force_full;
#endif
// F4_GAP_CHECK: when the distinct-vehicle proof fails, still use segments for every
// candidate whose trial route passes the overlap test of unchanged_others().
bool need_gap=false;
#ifdef F4_GAP_CHECK
#ifdef F4_EXACT_DISTINCT
const bool proven_free=candidate_independent;
#else
const bool proven_free=independent;
#endif
if(!proven_free && reuse && L>=24 && P!=D && !force_full){quick=true;need_gap=true;}
#endif
#ifdef F4_BLOCKING
if(futureWait[v]!=0)quick=false;
#endif
const bool initial_quick=quick;
#ifdef F4_PROFILE
#ifdef F4_EXACT_DISTINCT
if(!candidate_independent)++profile.quick_disabled_independent;
#else
if(!independent)++profile.quick_disabled_independent;
#endif
if(L<24)++profile.quick_disabled_short_route;
if(P==D)++profile.quick_disabled_same_factory;
#endif
vector<double> arr,leave,dist0,local0;
vector<int> loc,last;
vector<vector<double>> slack;
vector<Summary> front;
struct Suffix{double mn=1e100,mx=-1e100,sum=0;int count=0;};
vector<Suffix> suffix;
double extra=0;
int lastNew=-1;
// An original order may have separate groups on different vehicles.
// Recompute its maximum over fixed drops and its last local delivery.
vector<int> shared;
if(quick){
   loc.resize(L+1);arr.resize(L);leave.resize(L+1);dist0.resize(L+1);local0.resize(L+1);
   loc[0]=origin[v];leave[0]=departure[v];dist0[0]=prefix[v];last.assign(k,-1);
   for(int i=0;i<L;i++){
      const Node& z=nodes[old[i]];loc[i+1]=z.loc;
      int od=loc[i]*m+z.loc;
      arr[i]=leave[i]+travel[od];leave[i+1]=arr[i]+z.service;
      if(arr[i]<now || (i && loc[i]==z.loc && !(nodes[old[i-1]].load>0 && z.unload>0)))quick=false;
      dist0[i+1]=dist0[i]+dist[od];local0[i+1]=local0[i]+dist[od];
      for(int o:z.orders)last[o]=i;
   }
   if(mode[v]==4 && !get<9>(init[v]))quick=false;
   front.resize(L+1);slack.resize(L);suffix.resize(L+1);
   for(int o=0;o<k-1;o++){
      if(last[o]>=0){
          if(max(fixed[o],arr[last[o]])!=orders[o][1] || !orders[o][3])quick=false;
          if(fixed[o]>now)shared.push_back(o);
          else slack[last[o]].push_back(orders[o][0]-orders[o][1]);
      }else if(orders[o][3])front[0].add(orders[o][0]-orders[o][1],0);
      else extra+=max(0.,orders[o][1]-orders[o][0]);
   }
   lastNew=last.back();
   for(int i=0;i<L;i++){
      front[i+1]=front[i];
      for(double s:slack[i])front[i+1].add(s,0);
   }
   for(int i=L-1;i>=0;i--){
      auto &u=suffix[i];u=suffix[i+1];
      for(double s:slack[i]){u.mn=min(u.mn,s);u.mx=max(u.mx,s);u.sum+=s;u.count++;}
   }
}
#ifdef F4_PROFILE
if(initial_quick && !quick)++profile.quick_disabled_other;
#endif
double shift1=0,pickEnd=0,walk=0,walkKm=0;
int joinP=0;
Summary middle;
#include "gapcheck.inc"
auto beginP=[&](int p){
   bool left=p>0 && loc[p]==P;
   bool right=p<L && loc[p+1]==P && nodes[old[p]].unload==0;
   joinP=int(left);
   pickEnd=leave[p]+travel[loc[p]*m+P]+nodes[pk].service-1800*left;
   shift1=p<L?pickEnd+travel[P*m+loc[p+1]]-arr[p]-1800*right:0;
   middle=front[p];walk=dist0[p]+dist[loc[p]*m+P];walkKm=local0[p]+dist[loc[p]*m+P];
   firstBadMid=L;
};
auto advanceQ=[&](int p,int i){
   if(i==p && loc[p+1]==P && nodes[old[p]].unload==0)++joinP;
   double e=i==p?dist[P*m+loc[p+1]]:edges[v][i];
   walk+=e;walkKm+=e;
   if(quick && need_gap && firstBadMid==L && !(i==p && loc[p+1]==P && nodes[old[p]].unload==0) && inF(i,arr[i]+shift1))firstBadMid=i;
   for(double s:slack[i])middle.add(s,shift1);
};
// IEEE binary64, round-to-nearest-even. Inside one binade, adding the same
// distance to accumulators separated by an even number of ULPs preserves
// that separation, including ties. Precompute both parities backward.
// At boundaries fall back to individual additions, in original order.
struct Jump{int end=0,odd=1;};
auto bits=[](double x){uint64_t u;std::memcpy(&u,&x,8);return u;};
auto real=[](uint64_t u){double x;std::memcpy(&x,&u,8);return x;};
vector<Jump> jumps(quick?L+1:0);
vector<double> other;
if(quick){
   for(int w=v+1;w<n;w++)other.insert(other.end(),edges[w].begin(),edges[w].end());
   jumps[L].end=L;
   for(int i=L-1;i>=0;--i){
       const uint64_t a=bits(dist0[i]),b=bits(dist0[i+1]);
       jumps[i].end=i;
       if(a==0 || (a>>52)!=(b>>52))continue;
       uint64_t alt=bits(real(a+1)+edges[v][i]);
       if((alt>>52)!=(b>>52) || alt<b || alt>b+2)continue;
       Jump next=jumps[i+1];
       if((i+1)%128==0)next={i+1,1};
       jumps[i]={next.end,alt==b+1?next.odd:int(alt-b)};
   }
}
auto fold=[&](int i,double d){
   while(i<L){
      const auto [j,odd]=jumps[i];
      if(j>i+1){
          const uint64_t a=bits(dist0[i]),b=bits(d);
          if((a>>52)==(b>>52)){
              // Unsigned arithmetic allows signed bit offsets modulo 2^64.
              const uint64_t h=bits(dist0[j])+(b-a)+(((b^a)&1)?odd-1:0);
              if((h>>52)==(a>>52)){d=real(h);i=j;continue;}
          }
      }
      d+=edges[v][i++];
   }
   return d;
};
auto segments=[&](int p,int q,double top, double& tailOut,double& kmOut,int& stopsOut){
   int from=p==q?P:loc[q];
   bool left=q>p && from==D && nodes[old[q-1]].load==0;
   bool right=q<L && loc[q+1]==D;
   double day=p==q?pickEnd:leave[q]+shift1;
   double delivered=left?arr[q-1]+shift1:day+travel[from*m+D];
   double end=day+travel[from*m+D]+nodes[dl].service-1800*left;
   double shift2=q<L?end+travel[D*m+loc[q+1]]-arr[q]-1800*right:0;
   auto shifted=[&](int i){
     return i<p?arr[i]:(i<q?arr[i]+shift1:(right&&i==q?delivered:arr[i]+shift2));
   };
   double latestNew=max(fixed.back(),delivered);
   if(lastNew>=0)latestNew=max(latestNew,shifted(lastNew));
   Summary z=middle;
   for(int o:shared){
      const double a=max(fixed[o],shifted(last[o]));
      z.add(orders[o][0]-orders[o][1],a-orders[o][1]);
   }
   if(right)for(double s:slack[q])z.add(s,delivered-arr[q]);
   int start=q+right;
   auto& u=suffix[start];
   if(u.count && u.mx<min(0.,shift2)){
      z.minsl=min(z.minsl,u.mn-shift2);z.tard+=u.count*shift2-u.sum;
      z.push+=u.count*max(0.,shift2);z.mx=max(z.mx,shift2);z.late+=u.count;z.tight+=u.count;
   }else if(u.count){
      for(int i=start;i<L;i++)for(double s:slack[i])z.add(s,shift2);
   }
   double d=walk+dist[from*m+D], km2=walkKm+dist[from*m+D];
   if(q<L){
      double e=dist[D*m+loc[q+1]];d+=e;km2+=e;
      d=fold(q+1,d);km2=prefix[v]==0?d:fold(q+1,km2);
   }
   for(double e:other)d+=e;
   tailOut=max(0.,(q<L?leave[L]+shift2:end)-now);kmOut=km2;stopsOut=L+2-joinP-left-right;
   double ns=orders.back()[0]-latestNew,ms=nold?z.minsl:0;
   return Row{d-beforeDist,z.tard+extra+max(0.,-ns)-tard0,0,ns,cap-max(peak,top+qty),
             z.push/600.,z.loss/600.,z.mx/600.,ms/600.,nold?z.pos/nold/600.:0.,
             nold?double(z.tight)/nold:0.,double(z.late),max(0.,-ms)/600.};
};
