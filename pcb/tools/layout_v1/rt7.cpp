// Negotiated-congestion grid router, 4 layers: 0 F.Cu, 1 In1 (3V3 / power), 2 In2 (GND plane, no tracks), 3 B.Cu
#include <bits/stdc++.h>
using namespace std;
typedef float F;
const int NK=6,NV=2;const F HW[NK]={0.075f,0.125f,0.2f,0.3f,0.4f,0.6f};const F VR[NV]={0.225f,0.3f};const F CLR=0.15f,EDGE=0.3f;const F BW=58,BH=39;
F G;int NX,NY,NL=4,SZ,NN,NP,NKO;
struct Pad{F x,y,w,h;int lay,net;F dx,dy;int np;string id;int rnd;};
struct Net{string name;int k,plane;vector<int>pads;};
struct Ko{F a,b,c,d;int lay,kind;};
struct Pre{int t,net,l;F a,b,c,d,w;};vector<Pre>pre;F IS[4];vector<Net>net;vector<Pad>pad;vector<Ko>ko;
vector<short>sT[NK],sV[NV];vector<unsigned char>cT[NK],cV[NV];vector<F>hist;
inline int id(int l,int x,int y){return l*SZ+y*NX+x;}
void st(vector<short>&a,int i,short n){if(a[i]==-1)a[i]=n;else if(a[i]!=n)a[i]=-2;}
F rd(F x,F y,const Pad&p){if(p.rnd){F r=min(p.w,p.h)/2,ex=p.w/2-r,ey=p.h/2-r;F dx=max(0.f,fabs(x-p.x)-ex),dy=max(0.f,fabs(y-p.y)-ey);return max(0.f,sqrt(dx*dx+dy*dy)-r);}F dx=max(0.f,fabs(x-p.x)-p.w/2),dy=max(0.f,fabs(y-p.y)-p.h/2);return sqrt(dx*dx+dy*dy);}
void buildStatic(){
 for(auto&a:sT)a.assign(SZ*NL,-1);for(auto&a:sV)a.assign(SZ*NL,-1);
 for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){F X=x*G,Y=y*G,e=min(min(X,BW-X),min(Y,BH-Y));for(int l=0;l<NL;l++){int i=id(l,x,y);for(int k=0;k<NK;k++)if(e<EDGE+HW[k]-1e-4)sT[k][i]=-2;for(int v=0;v<NV;v++)if(e<EDGE+VR[v]-1e-4)sV[v][i]=-2;}}
 for(auto&p:pad){F R=1.0f+max(p.w,p.h);int x0=max(0,(int)floor((p.x-R)/G)),x1=min(NX-1,(int)ceil((p.x+R)/G)),y0=max(0,(int)floor((p.y-R)/G)),y1=min(NY-1,(int)ceil((p.y+R)/G));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){F d=rd(x*G,y*G,p);for(int l=0;l<NL;l++){if(p.lay!=9&&p.lay!=l)continue;int i=id(l,x,y);short n=p.np||p.net<0?-2:p.net;F c=p.np?0.21f:CLR;
    for(int k=0;k<NK;k++)if(d<HW[k]+c-1e-4)st(sT[k],i,n);
    for(int v=0;v<NV;v++){if(d<VR[v]+c-1e-4)st(sV[v],i,n);if(d<VR[v]+0.06f)sV[v][i]=-2;}}}}
 for(auto&q:pre){F hw=q.t?VR[(int)q.w]:q.w/2;for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){F X=x*G,Y=y*G,vx=q.c-q.a,vy=q.d-q.b,L2=vx*vx+vy*vy,t=L2>0?max(0.f,min(1.f,((X-q.a)*vx+(Y-q.b)*vy)/L2)):0,d=hypot(X-q.a-t*vx,Y-q.b-t*vy)-hw;if(d>1)continue;for(int l=0;l<NL;l++){if(!q.t&&l!=q.l)continue;int i=id(l,x,y);for(int k=0;k<NK;k++)if(d<HW[k]+CLR-1e-4)st(sT[k],i,q.net);for(int v=0;v<NV;v++){if(d<VR[v]+CLR-1e-4)st(sV[v],i,q.net);if(q.t&&d<VR[v]+0.1f)sV[v][i]=-2;}}}}
 for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){F X=x*G,Y=y*G;for(int k=0;k<NK;k++)if(X>IS[0]-HW[k]-0.15&&X<IS[2]+HW[k]+0.15&&Y>IS[1]-HW[k]-0.15&&Y<IS[3]+HW[k]+0.15)sT[k][id(1,x,y)]=-2;}
 for(auto&q:ko){for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){F X=x*G,Y=y*G,d;if(q.kind==2)d=max(0.f,(F)hypot(X-q.a,Y-q.b)-q.c);else d=hypot(max(0.f,max(q.a-X,X-q.c)),max(0.f,max(q.b-Y,Y-q.d)));
   for(int l=0;l<NL;l++){int i=id(l,x,y);for(int v=0;v<NV;v++)if(d<VR[v])sV[v][i]=-2;if(q.lay==9&&l!=2&&l!=1||q.lay==l)for(int k=0;k<NK;k++)if(d<HW[k]&&(q.kind==2||sT[k][i]==-1))sT[k][i]=-2;}}}
}
struct Nd{int i;signed char k;};// path node, class (or 10+v for via at this node to next)
struct Rt{vector<vector<Nd>>paths;vector<array<int,3>>vias;vector<int>tt[NK],tv[NV];bool ok=true;};
vector<Rt>rt;vector<int>mark;int mk=0;vector<pair<int,int>>disc[NK+NV][NK+NV];
F rad(int a){return a<NK?HW[a]:VR[a-NK];}
void initDisc(){for(int a=0;a<NK+NV;a++)for(int b=0;b<NK+NV;b++){F R=rad(a)+rad(b)+CLR-1e-4;int r=ceil(R/G);for(int y=-r;y<=r;y++)for(int x=-r;x<=r;x++)if(hypot(x*G,y*G)<R)disc[a][b].push_back({x,y});}}
void occupy(int n){Rt&r=rt[n];for(int b=0;b<NK+NV;b++){mk++;auto&L=b<NK?r.tt[b]:r.tv[b-NK];auto&C=b<NK?cT[b]:cV[b-NK];L.clear();
  auto put=[&](int l,int x,int y,int a){for(auto&d:disc[a][b]){int X=x+d.first,Y=y+d.second;if(X<0||Y<0||X>=NX||Y>=NY)continue;int i=id(l,X,Y);if(mark[i]!=mk){mark[i]=mk;C[i]++;L.push_back(i);}}};
  for(auto&p:r.paths)for(auto&q:p){int l=q.i/SZ,o=q.i%SZ;put(l,o%NX,o/NX,q.k);}
  for(auto&v:r.vias)for(int l=0;l<NL;l++)put(l,v[0],v[1],NK+v[2]);}}
void release(int n){Rt&r=rt[n];for(int b=0;b<NK;b++){for(int i:r.tt[b])cT[b][i]--;r.tt[b].clear();}for(int b=0;b<NV;b++){for(int i:r.tv[b])cV[b][i]--;r.tv[b].clear();}r.paths.clear();r.vias.clear();r.ok=true;}
vector<F>gs;vector<int>par;vector<signed char>kl;vector<int>seen,clo;int sk=0;vector<int>tree;int tk=0;vector<int>goal;int gk=0;
F P_=0.5f;// present factor
const int DX[8]={1,1,0,-1,-1,-1,0,1},DY[8]={0,1,1,1,0,-1,-1,-1};
F LC[4]={1,1.9f,99,1};F LP=1.0f,LS=4.0f;
inline bool okS(short s,int n){return s==-1||s==n;}
// best class at node: returns cost multiplier, class in k; -1 blocked
inline F nodeCost(int n,int km,int i,int l,int&k){F best=1e9;int bk=-1;F lc=LC[l];if(l==1){lc=km>=3?LP:km==2?LP*1.3f:LS;if(net[n].plane==2)lc=1;}
 for(int q=km;q>=0;q--){if(!okS(sT[q][i],n))continue;static const F PK[6]={40,12,2.6f,1.7f,1.25f,1};F c=lc*(km>=3?PK[q]/PK[km]:1+0.21f*(km-q));int o=cT[q][i];c=(c+hist[i])*(1+P_*o);if(c<best){best=c;bk=q;}if(o==0)break;}
 k=bk;return bk<0?-1:best;}
vector<char>mainI;
void island(int n){const int K=2;vector<int>lab(SZ,0);mainI.assign(SZ,0);int L=0,bl=0,bs=0;vector<int>stk;auto fr=[&](int o){int i=SZ+o;return okS(sT[K][i],n)&&cT[K][i]==0;};
 for(int s=0;s<SZ;s++)if(!lab[s]&&fr(s)){L++;int c=0;stk.assign(1,s);lab[s]=L;while(stk.size()){int o=stk.back();stk.pop_back();c++;int x=o%NX,y=o/NX;for(int d=0;d<8;d+=2){int X=x+DX[d],Y=y+DY[d];if(X<0||Y<0||X>=NX||Y>=NY)continue;int j=Y*NX+X;if(!lab[j]&&fr(j)){lab[j]=L;stk.push_back(j);}}}if(c>bs){bs=c;bl=L;}}
 for(int s=0;s<SZ;s++)mainI[s]=lab[s]==bl;}
bool route1(int n,vector<int>&src,int plane,vector<array<F,4>>&tg,vector<Nd>&path,vector<array<int,3>>&vias,int&end){
 sk++;typedef pair<F,int>PQ;static vector<PQ>h;h.clear();auto cmp=[](const PQ&a,const PQ&b){return a.first>b.first;};int km=net[n].k;int vt=km>=3?1:0;
 auto H=[&](int x,int y){if(plane)return 0.f;F b=1e9;for(auto&t:tg){F dx=max(0.f,max(t[0]-x,x-t[2])),dy=max(0.f,max(t[1]-y,y-t[3]));F d=max(dx,dy)+0.4142f*min(dx,dy);b=min(b,d);}return b*0.8f;};
 for(int i:src){seen[i]=sk;gs[i]=0;par[i]=-1;kl[i]=0;int o=i%SZ;h.push_back({H(o%NX,o/NX),i});push_heap(h.begin(),h.end(),cmp);}
 long ex=0;end=-1;
 while(h.size()){pop_heap(h.begin(),h.end(),cmp);auto[f,i]=h.back();h.pop_back();if(clo[i]==sk)continue;clo[i]=sk;ex++;int l=i/SZ,o=i%SZ,x=o%NX,y=o/NX;
  if(goal[i]==gk){end=i;break;}
  if(plane&&l==(plane==1?2:1)&&par[i]>=0&&(plane==1||mainI[o])){end=i;break;}
  F g0=gs[i];int p=par[i];int pd=-1;if(p>=0&&p/SZ==l){int dx=x-(p%SZ)%NX,dy=y-(p%SZ)/NX;for(int d=0;d<8;d++)if(DX[d]==dx&&DY[d]==dy)pd=d;}
  for(int d=0;d<8;d++){int X=x+DX[d],Y=y+DY[d];if(X<0||Y<0||X>=NX||Y>=NY)continue;if(pd>=0){int t=abs(d-pd);t=min(t,8-t);if(t>2)continue;}int j=id(l,X,Y);if(clo[j]==sk||l==2)continue;int k;F c=nodeCost(n,km,j,l,k);if(c<0)continue;
   F ng=g0+c*((d&1)?1.4142f:1)+(pd>=0&&pd!=d?0.35f:0);if(seen[j]!=sk||ng<gs[j]){seen[j]=sk;gs[j]=ng;par[j]=i;kl[j]=k;h.push_back({ng+H(X,Y),j});push_heap(h.begin(),h.end(),cmp);}}
  // via
  int vv=-1;F vc=0;for(int v=vt;v>=0;v--){bool ok=true;int c=0;F hh=0;for(int q=0;q<NL;q++){int j=id(q,x,y);if(!okS(sV[v][j],n)){ok=false;break;}c+=cV[v][j];hh+=hist[j];}if(!ok)continue;vv=v;vc=((plane?6:13)+(vt-v)*5+hh)*(1+P_*c);break;}
  bool own=false;for(auto&q:rt[n].vias){int dx=q[0]-x,dy=q[1]-y;if(!dx&&!dy){own=true;vv=q[2];vc=0;break;}if(vv>=0&&hypot(dx*G,dy*G)<0.55f)vv=-1;}
  if(vv>=0)for(int q=0;q<NL;q++){if(q==l)continue;if(q==2&&plane!=1)continue;int j=id(q,x,y);if(clo[j]==sk)continue;int k=0;F c=q==2?0:nodeCost(n,km,j,q,k);if(c<0)continue;F ng=g0+vc;if(seen[j]!=sk||ng<gs[j]){seen[j]=sk;gs[j]=ng;par[j]=i;kl[j]=(own?20:10)+vv;h.push_back({ng+H(x,y),j});push_heap(h.begin(),h.end(),cmp);}}
 }
 if(end<0)return false;int i=end;path.clear();
 // class of a via arrival node is taken from the next track node; stored as class 0 dot
 vector<int>seq;while(i>=0){seq.push_back(i);i=par[i];}reverse(seq.begin(),seq.end());
 for(size_t q=0;q<seq.size();q++){int j=seq[q];if(q&&kl[j]>=10&&kl[j]<20){int o=j%SZ;vias.push_back({o%NX,o/NX,kl[j]-10});}
  int k;if(q&&kl[j]<10)k=kl[j];else{k=0;if(q+1<seq.size()&&kl[seq[q+1]]<10){k=kl[seq[q+1]];while(k>0&&(!okS(sT[k][j],n)||cT[k][j]))k--;}}path.push_back({j,(signed char)k});}
 return true;}
bool routeNet(int n){Net&N=net[n];Rt&r=rt[n];r.ok=true;
 // group pads: touching pads of one net on a common layer are one component
 vector<int>P=N.pads;int m=P.size();vector<int>c(m);iota(c.begin(),c.end(),0);function<int(int)>f=[&](int a){return c[a]==a?a:c[a]=f(c[a]);};
 for(int a=0;a<m;a++)for(int b=a+1;b<m;b++){auto&p=pad[P[a]],&q=pad[P[b]];if((p.lay==q.lay||p.lay==9||q.lay==9)&&fabs(p.x-q.x)<=(p.w+q.w)/2+1e-3&&fabs(p.y-q.y)<=(p.h+q.h)/2+1e-3)c[f(a)]=f(b);}
 auto nodes=[&](int a,vector<int>&o){auto&p=pad[P[a]];F mx=min(0.08f,p.w/4),my=min(0.08f,p.h/4);bool any=false;for(int y=max(0,(int)ceil((p.y-p.h/2+my)/G-1e-3));y<=(p.y+p.h/2-my)/G+1e-3&&y<NY;y++)for(int x=max(0,(int)ceil((p.x-p.w/2+mx)/G-1e-3));x<=(p.x+p.w/2-mx)/G+1e-3&&x<NX;x++){if(p.rnd&&(rd(x*G,y*G,p)>0||hypot(max(0.f,(F)fabs(x*G-p.x)-(p.w/2-min(p.w,p.h)/2)),max(0.f,(F)fabs(y*G-p.y)-(p.h/2-min(p.w,p.h)/2)))>min(p.w,p.h)/2-0.08f))continue;for(int l=0;l<NL;l++)if(l!=2&&(p.lay==9||p.lay==l)){o.push_back(id(l,x,y));any=true;}}
   if(!any){int x=lround(p.x/G),y=lround(p.y/G);if(x<0||y<0||x>=NX||y>=NY)return;for(int l=0;l<NL;l++)if(l!=2&&(p.lay==9||p.lay==l))o.push_back(id(l,x,y));}};
 map<int,vector<int>>cm;for(int a=0;a<m;a++)cm[f(a)].push_back(a);
 vector<vector<int>>comp;for(auto&q:cm)comp.push_back(q.second);
 vector<char>done(comp.size(),0);vector<int>treeN;
 auto addPath=[&](vector<Nd>&p){for(auto&q:p)if(q.i/SZ!=2)treeN.push_back(q.i);r.paths.push_back(p);for(auto&w:r.vias)for(int l=0;l<NL;l++)if(l!=2)treeN.push_back(id(l,w[0],w[1]));};
 if(N.plane){if(N.plane==2)island(n);if(N.plane==1)for(auto&w:pre)if(w.t&&w.net==n)for(int l:{0,3}){int x=lround(w.a/G),y=lround(w.b/G);treeN.push_back(id(l,x,y));}
  for(size_t q=0;q<comp.size();q++){bool th=false;for(int a:comp[q])if(pad[P[a]].lay==9){if(N.plane==1)th=true;else{vector<int>s;nodes(a,s);for(int i:s)if(i/SZ==1&&mainI[i%SZ])th=true;}}if(th){done[q]=1;for(int a:comp[q])nodes(a,treeN);}}
  for(size_t q=0;q<comp.size();q++){if(done[q])continue;vector<int>s;for(int a:comp[q])nodes(a,s);gk++;for(int i:treeN)goal[i]=gk;vector<Nd>p;vector<array<int,3>>v;int e;vector<array<F,4>>t;if(!route1(n,s,N.plane,t,p,v,e)){r.ok=false;continue;}for(auto&z:v)r.vias.push_back(z);addPath(p);for(int i:s)treeN.push_back(i);}
  return r.ok;}
 // start from the component nearest the net centroid
 F cx=0,cy=0;for(int a:P){cx+=pad[a].x;cy+=pad[a].y;}cx/=m;cy/=m;int bs=0;F bd=1e9;for(size_t q=0;q<comp.size();q++){auto&p=pad[P[comp[q][0]]];F d=hypot(p.x-cx,p.y-cy);if(d<bd)bd=d,bs=q;}
 done[bs]=1;for(int a:comp[bs])nodes(a,treeN);
 for(size_t it=1;it<comp.size();it++){gk++;vector<array<F,4>>t;for(size_t q=0;q<comp.size();q++)if(!done[q])for(int a:comp[q]){vector<int>s;nodes(a,s);for(int i:s)goal[i]=gk;auto&p=pad[P[a]];t.push_back({(p.x-p.w/2)/G,(p.y-p.h/2)/G,(p.x+p.w/2)/G,(p.y+p.h/2)/G});}
  vector<Nd>p;vector<array<int,3>>v;int e;if(!route1(n,treeN,0,t,p,v,e)){r.ok=false;return false;}for(auto&z:v)r.vias.push_back(z);addPath(p);
  for(size_t q=0;q<comp.size();q++)if(!done[q]){vector<int>s;for(int a:comp[q])nodes(a,s);if(find(s.begin(),s.end(),e)!=s.end()){done[q]=1;for(int i:s)treeN.push_back(i);}}}
 return true;}
int conflicts(int n,bool h,F hi){int c=0;Rt&r=rt[n];for(auto&p:r.paths)for(auto&q:p){if(q.i/SZ==2)continue;if(cT[q.k][q.i]>1){c++;if(h)hist[q.i]+=hi;}}
 for(auto&v:r.vias)for(int l=0;l<NL;l++){int i=id(l,v[0],v[1]);if(cV[v[2]][i]>1){c++;if(h)hist[i]+=hi*3;}}return c;}
int main(int c,char**v){ifstream f(v[1]);double lim=atof(v[3]);int verbose=c>4?atoi(v[4]):1;if(c>5)LS=atof(v[5]);if(c>6)LP=atof(v[6]);f>>G>>NN>>NP>>NKO;int npr;f>>npr;for(auto&q:IS)f>>q;pre.resize(npr);net.resize(NN);pad.resize(NP);ko.resize(NKO);for(auto&n:net)f>>n.name>>n.k>>n.plane;for(int i=0;i<NP;i++){auto&p=pad[i];f>>p.x>>p.y>>p.w>>p.h>>p.lay>>p.net>>p.dx>>p.dy>>p.np>>p.rnd>>p.id;if(p.net>=0)net[p.net].pads.push_back(i);}for(auto&k:ko)f>>k.a>>k.b>>k.c>>k.d>>k.lay>>k.kind;for(auto&q:pre)f>>q.t>>q.net>>q.l>>q.a>>q.b>>q.c>>q.d>>q.w;
 NX=lround(BW/G)+1;NY=lround(BH/G)+1;SZ=NX*NY;int T=SZ*NL;for(auto&a:cT)a.assign(T,0);for(auto&a:cV)a.assign(T,0);hist.assign(T,0);mark.assign(T,0);gs.assign(T,0);par.assign(T,-1);kl.assign(T,0);seen.assign(T,0);clo.assign(T,0);goal.assign(T,0);buildStatic();initDisc();rt.resize(NN);
 vector<int>ord;for(int i=0;i<NN;i++)if(net[i].pads.size()>1&&net[i].plane!=9)ord.push_back(i);
 for(auto&q:pre)if(net[q.net].plane!=1){Pad z;z.x=(q.a+q.c)/2;z.y=(q.b+q.d)/2;if(q.t){z.w=z.h=VR[(int)q.w]*2;z.lay=9;z.rnd=1;}else{z.w=fabs(q.a-q.c)+q.w;z.h=fabs(q.b-q.d)+q.w;z.lay=q.l;z.rnd=0;}z.net=q.net;z.np=0;z.id="pre";net[q.net].pads.push_back(pad.size());pad.push_back(z);}
 auto sz=[&](int n){F x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(int a:net[n].pads){auto&p=pad[a];x0=min(x0,p.x);x1=max(x1,p.x);y0=min(y0,p.y);y1=max(y1,p.y);}return x1-x0+y1-y0;};
 sort(ord.begin(),ord.end(),[&](int a,int b){auto pk=[&](int z){return net[z].plane==2?2:net[z].plane?-1:net[z].k>=2?0:1;};int pa=pk(a),pb=pk(b);if(pa!=pb)return pa<pb;return sz(a)<sz(b);});
 auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
 set<string>rip;bool init=c>8;if(init){map<string,int>ix;for(int i=0;i<NN;i++)ix[net[i].name]=i;stringstream ss(v[8]);string z;while(getline(ss,z,','))rip.insert(z);
  ifstream g(v[7]);string l;while(getline(g,l)){stringstream s(l);string t,n;s>>t>>n;int i=ix.at(n);if(t=="V"){F x,y;int k;s>>x>>y>>k;rt[i].vias.push_back({(int)lround(x/G),(int)lround(y/G),k});}
   else{int la;F x1,y1,x2,y2,w;s>>la>>x1>>y1>>x2>>y2>>w;int k=0;for(int a=0;a<NK;a++)if(fabs(HW[a]*2-w)<1e-3)k=a;int a=lround(x1/G),b=lround(y1/G),d=lround(x2/G),e=lround(y2/G),m=max(abs(d-a),abs(e-b));vector<Nd>p;for(int j=0;j<=m;j++)p.push_back({id(la,a+(d-a)*j/m,b+(e-b)*j/m),(signed char)k});rt[i].paths.push_back(p);}}
  for(int n:ord)occupy(n);P_=1.5f;}
 int bestc=1e9;int it;for(it=1;it<=400&&el()<lim;it++){int rr=0;for(int n:ord){if(it==1&&init&&!rip.count(net[n].name))continue;if(it>1&&net[n].plane!=2&&conflicts(n,false,0)==0&&rt[n].ok)continue;release(n);routeNet(n);occupy(n);rr++;if(el()>lim*1.1)break;}
  int cn=0,cc=0,bad=0;for(int n:ord){int k=conflicts(n,true,it<3?0.3f:0.8f);if(k){cn++;cc+=k;}if(!rt[n].ok)bad++;}
  if(verbose&&(it<4||it%5==0||cn==0))fprintf(stderr,"it %d rerouted %d conflict nets %d nodes %d failed %d t %.1f\n",it,rr,cn,cc,bad,el());
  P_=min(P_*1.35f,60.f);bestc=min(bestc,cn);if(cn==0)break;}
 double len=0;int nv=0;int cn=0,cc=0,bad=0;string bl;for(int n:ord){int k=conflicts(n,false,0);if(k){cn++;cc+=k;bl+=net[n].name.substr(net[n].name.rfind('/')+1)+":"+to_string(k)+" ";}if(!rt[n].ok){bad++;bl+="!"+net[n].name+" ";}for(auto&p:rt[n].paths)for(size_t q=1;q<p.size();q++)if(p[q].i/SZ==p[q-1].i/SZ){int a=p[q].i%SZ,b=p[q-1].i%SZ;len+=hypot(a%NX-b%NX,a/NX-b/NX)*G;}nv+=rt[n].vias.size();}
 printf("%s iters %d conflict_nets %d nodes %d failed %d len %.0f vias %d t %.0f | %s\n",v[1],it,cn,cc,bad,len,nv,el(),bl.substr(0,300).c_str());
 ofstream o(v[2]);for(int n:ord){for(auto&w:rt[n].vias)o<<"V "<<net[n].name<<" "<<w[0]*G<<" "<<w[1]*G<<" "<<w[2]<<"\n";for(auto&p:rt[n].paths){size_t q=1;while(q<p.size()){if(p[q].i/SZ!=p[q-1].i/SZ){q++;continue;}size_t s=q;int d=p[q].i-p[q-1].i;int kk=min(p[s-1].k,p[s].k);while(q+1<p.size()&&p[q+1].i-p[q].i==d&&min(p[q].k,p[q+1].k)==kk)q++;int a=p[s-1].i%SZ,b=p[q].i%SZ;o<<"S "<<net[n].name<<" "<<p[s].i/SZ<<" "<<(a%NX)*G<<" "<<(a/NX)*G<<" "<<(b%NX)*G<<" "<<(b/NX)*G<<" "<<HW[kk]*2<<"\n";q++;}}}
}
