// F_i = set of start times at which old stop i would fail the overlap test of
// unchanged_others(). All times are integers, so intervals are stored closed.
using Iv=pair<long long,long long>;
vector<vector<Iv>> forbid;
vector<char> prefixBad;
struct Piece{long long hi;int label;};          // map key = lo
map<long long,Piece> lastBad;                   // shift -> largest old stop that fails
vector<vector<double>> st,en;
vector<char> built;
int firstBadMid=0;
if(quick && need_gap){
  auto integral=[](double x){return x==std::floor(x) && std::abs(x)<1e15;};
  if(!integral(now))quick=false;
  for(int i=0;i<L && quick;i++)if(!integral(arr[i])||!integral(nodes[old[i]].service))quick=false;
  if(!integral(nodes[pk].service)||!integral(nodes[dl].service))quick=false;
}
if(quick && need_gap){
  st.resize(m);en.resize(m);built.assign(m,0);
}
auto others=[&](int f){
  if(built[f])return;
  built[f]=1;
  for(const auto& b:busy[f])if(b.v!=v){
    if(b.start!=std::floor(b.start)||b.end!=std::floor(b.end))quick=false;
    st[f].push_back(b.start);en[f].push_back(b.end);
  }
  sort(st[f].begin(),st[f].end());sort(en[f].begin(),en[f].end());
};
// Same predicate as unchanged_others: count(b.end>start && b.start<start+service)>=cap.
#ifdef F4_OCCUPANCY
auto fails=[&](int f,double start,double service){
  if(start<now)return true;
  return portsTaken(f,v,start,service);
};
if(quick && need_gap){
  forbid.resize(L);prefixBad.assign(L+1,0);
  for(int i=0;i<L;i++){
    const long long sv=(long long)nodes[old[i]].service;
    for(const auto& r:fullRanges(loc[i+1],v)){
      if(r.first!=std::floor(r.first)||r.second!=std::floor(r.second))quick=false;
      const long long lo=(long long)r.first-sv+1,hi=(long long)r.second-1;
      if(!forbid[i].empty() && lo<=forbid[i].back().second+1)forbid[i].back().second=hi;
      else forbid[i].push_back({lo,hi});
    }
  }
}
#else
auto fails=[&](int f,double start,double service){
  if(start<now)return true;                       // let the general path decide
  others(f);
  long long c=(lower_bound(st[f].begin(),st[f].end(),start+service)-st[f].begin())
             -(upper_bound(en[f].begin(),en[f].end(),start)-en[f].begin());
  return c>=caps[f];
};
if(quick && need_gap){
  forbid.resize(L);prefixBad.assign(L+1,0);
  for(int i=0;i<L;i++){
    const int f=loc[i+1];const double sv=nodes[old[i]].service;
    others(f);
    if(int(st[f].size())>=caps[f]){
      // booking b overlaps iff start in (b.start-service, b.end)
      size_t a=0,z=0;int c=0;long long open=0;bool on=false;
      while(z<en[f].size()){
        double lo=a<st[f].size()?st[f][a]-sv:1e300, hi=en[f][z];
        double x=min(lo,hi);
        while(z<en[f].size() && en[f][z]==x){--c;++z;}
        if(on && c<caps[f]){ if(open+1<=(long long)x-1)forbid[i].push_back({open+1,(long long)x-1}); on=false; }
        while(a<st[f].size() && st[f][a]-sv==x){++c;++a;}
        if(!on && c>=caps[f]){open=(long long)x;on=true;}
      }
    }
  }
}
#endif
auto inF=[&](int i,double x){
  if(x<now)return true;
  const auto& F=forbid[i];
  auto it=upper_bound(F.begin(),F.end(),Iv{(long long)x,std::numeric_limits<long long>::max()});
  return it!=F.begin() && prev(it)->second>=(long long)x;
};
if(quick && need_gap){
  for(int i=0;i<L;i++)prefixBad[i+1]=prefixBad[i]||inF(i,arr[i]);
  // Highest stop first; only fill shifts that no later stop has already claimed.
  for(int i=L-1;i>=0;--i)for(auto [lo0,hi0]:forbid[i]){
    long long lo=lo0-(long long)arr[i], hi=hi0-(long long)arr[i];
    auto it=lastBad.upper_bound(lo);
    if(it!=lastBad.begin() && prev(it)->second.hi>=lo)lo=prev(it)->second.hi+1;
    while(lo<=hi){
      if(it==lastBad.end() || it->first>hi){lastBad.emplace_hint(it,lo,Piece{hi,i});break;}
      if(it->first>lo)lastBad.emplace_hint(it,lo,Piece{it->first-1,i});
      lo=it->second.hi+1;++it;
    }
  }
}
// Walk the trial route of (p,q) by its five parts, mirroring push() coalescing.
auto gapFree=[&](int p,int q){
  const bool leftP=p>0 && loc[p]==P;
  const bool rightP=q>p && loc[p+1]==P && nodes[old[p]].unload==0;
  if(prefixBad[p-leftP])return false;
  double pickStart,pickService=nodes[pk].service;
  if(leftP){pickStart=arr[p-1];pickService+=nodes[old[p-1]].service-1800;}
  else{pickStart=leave[p]+travel[loc[p]*m+P];if(rightP)pickService+=nodes[old[p]].service-1800;}
  if(fails(P,pickStart,pickService))return false;
  const int from=p==q?P:loc[q];
  const bool leftD=q>p && from==D && nodes[old[q-1]].load==0;
  const bool rightD=q<L && loc[q+1]==D;
  if(q>p && firstBadMid<q-leftD)return false;
  const double day=p==q?pickEnd:leave[q]+shift1;
  const double delivered=leftD?arr[q-1]+shift1:day+travel[from*m+D];
  double dService=nodes[dl].service;
  if(leftD)dService+=nodes[old[q-1]].service-1800;
  else if(rightD)dService+=nodes[old[q]].service-1800;
  if(fails(D,delivered,dService))return false;
  if(q+rightD<L){
    const double end=day+travel[from*m+D]+nodes[dl].service-1800*leftD;
    const double shift2=end+travel[D*m+loc[q+1]]-arr[q]-1800*rightD;
    const long long s=(long long)shift2;
    if(shift2!=std::floor(shift2) || arr[q+rightD]+shift2<now)return false;
    auto it=lastBad.upper_bound(s);
    if(it!=lastBad.begin() && prev(it)->second.hi>=s && prev(it)->second.label>=q+rightD)return false;
  }
#ifdef F4_BLOCKING
  for(const auto& c:needs[v]){
    if(c.j<p)continue;              // unchanged, or merged: same start, longer service
    double x;
    if(c.j<q)x=(c.j==p && rightP)?pickStart:arr[c.j]+shift1;
    else if(c.j==q && rightD)x=delivered;
    else x=arr[c.j]+(day+travel[from*m+D]+nodes[dl].service-1800*leftD
                     +travel[D*m+loc[q+1]]-arr[q]-1800*rightD);
    if(c.waited || !(x<c.from && x+nodes[old[c.j]].service>=c.hi))return false;
  }
#endif
  return quick;
};
