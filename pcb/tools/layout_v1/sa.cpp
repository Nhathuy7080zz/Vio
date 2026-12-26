// Placement refiner: simulated annealing on courtyards, wirelength and pin pairs.
#include <bits/stdc++.h>
using namespace std;
struct R{double a,b,c,d;};
struct Pad{double x,y;int n;};
struct Part{string ref;double x,y;int rot,side,cls,fixed;double x0,y0,x1,y1;vector<int>rots;int sides;vector<R>own,opp;vector<Pad>pads;vector<int>nets;vector<int>prs;};
int N,M;vector<Part>P;vector<double>W;struct Pr{int a,pa,b,pb;double w;};vector<Pr>prs;struct K{int s;R r;};vector<K>ko;
vector<vector<pair<int,int>>>np;
double LANE=0.2;
static inline void rotp(double x,double y,int r,double&X,double&Y){switch(r){case 0:X=x;Y=y;break;case 90:X=y;Y=-x;break;case 180:X=-x;Y=-y;break;default:X=-y;Y=x;}}
static inline void padpos(const Part&p,int i,double&X,double&Y){double y=p.side?-p.pads[i].y:p.pads[i].y;rotp(p.pads[i].x,y,p.rot,X,Y);X+=p.x;Y+=p.y;}
static inline R place(const Part&p,R r){if(p.side){double t=r.b;r.b=-r.d;r.d=-t;}double X1,Y1,X2,Y2;rotp(r.a,r.b,p.rot,X1,Y1);rotp(r.c,r.d,p.rot,X2,Y2);return{min(X1,X2)+p.x,min(Y1,Y2)+p.y,max(X1,X2)+p.x,max(Y1,Y2)+p.y};}
struct Rc{R r;int s;};vector<vector<Rc>>rc;
int NR=0;vector<int>off;alignas(64) float ra[512],rb[512],rcx[512],rd[512];alignas(64) int rs[512],ro[512];
void upd(int i){auto&v=rc[i];v.clear();for(auto&r:P[i].own)v.push_back({place(P[i],r),P[i].side});for(auto&r:P[i].opp)v.push_back({place(P[i],r),1-P[i].side});int q=off[i];for(auto&a:v){ra[q]=a.r.a;rb[q]=a.r.b;rcx[q]=a.r.c;rd[q]=a.r.d;rs[q]=a.s;ro[q]=i;q++;}}
static inline double ov(const R&a,const R&b,double m){double dx=min(a.c,b.c)-max(a.a,b.a)+m,dy=min(a.d,b.d)-max(a.b,b.b)+m;if(dx<=1e-6||dy<=1e-6)return 0;double k=min(dx,dy);return k*(0.6+0.25*min(max(dx,dy),4.0))+0.15;}
double ovl(int i,int skip=-1){float s=0;const float m=LANE;for(auto&a:rc[i]){const float A=a.r.a,B=a.r.b,C=a.r.c,D=a.r.d;const int sd=a.s;float t=0;
  for(int q=0;q<NR;q++){float dx=min(C,rcx[q])-max(A,ra[q])+m,dy=min(D,rd[q])-max(B,rb[q])+m;float k=min(dx,dy),l=min(max(dx,dy),4.f);
    t+=(k>1e-5f&&rs[q]==sd&&ro[q]!=i&&ro[q]!=skip)?k*(0.6f+0.25f*l)+0.15f:0.f;}
  s+=t;for(auto&k:ko)if(k.s==a.s)s+=ov(a.r,k.r,0);}
  return s;}
bool selfedge(int i){string&r=P[i].ref;return r[0]=='J'&&r!="J6"&&r!="J8"&&r!="JP1";}
double edge(int i){if(P[i].fixed||selfedge(i))return 0;double s=0;for(auto&a:rc[i]){s+=max(0.,-a.r.a)+max(0.,-a.r.b)+max(0.,a.r.c-58)+max(0.,a.r.d-39);}return s*3;}
double netc(int n){if(W[n]==0)return 0;double x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;for(auto&q:np[n]){double X,Y;padpos(P[q.first],q.second,X,Y);x0=min(x0,X);x1=max(x1,X);y0=min(y0,Y);y1=max(y1,Y);}return W[n]*(x1-x0+y1-y0);}
double prc(const Pr&p){double X,Y,A,B;padpos(P[p.a],p.pa,X,Y);padpos(P[p.b],p.pb,A,B);double d=fabs(X-A)+fabs(Y-B);double e=max(0.,d-1.5);double r=p.w*0.45*(d+0.10*e*e);if(P[p.a].side!=P[p.b].side)r+=p.w*0.6;return r;}
vector<int>st1,st2;int stamp=0;
double local(int i,int j){stamp++;double s=0;for(int k:{i,j}){if(k<0)continue;for(int n:P[k].nets)if(st1[n]!=stamp){st1[n]=stamp;s+=netc(n);}for(int q:P[k].prs)if(st2[q]!=stamp){st2[q]=stamp;s+=prc(prs[q]);}}return s;}
double total(double L,double&o,double&w){o=0;w=0;for(int i=0;i<N;i++){for(auto&a:rc[i]){for(int j=i+1;j<N;j++)for(auto&b:rc[j])if(a.s==b.s)o+=ov(a.r,b.r,LANE);for(auto&k:ko)if(k.s==a.s)o+=ov(a.r,k.r,0);}o+=edge(i);}for(int n=0;n<M;n++)w+=netc(n);for(auto&p:prs)w+=prc(p);return w+L*o;}
int main(int c,char**v){ifstream f(v[1]);int seed=atoi(v[3]);double secs=atof(v[4]),T0=atof(v[5]);LANE=atof(v[6]);f>>N>>M;P.resize(N);np.resize(M);
 for(int i=0;i<N;i++){auto&p=P[i];f>>p.ref>>p.x>>p.y>>p.rot>>p.side>>p.cls>>p.fixed;f>>p.x0>>p.y0>>p.x1>>p.y1;int k;f>>k;p.rots.resize(k);for(auto&r:p.rots)f>>r;f>>p.sides;f>>k;p.own.resize(k);for(auto&r:p.own)f>>r.a>>r.b>>r.c>>r.d;f>>k;p.opp.resize(k);for(auto&r:p.opp)f>>r.a>>r.b>>r.c>>r.d;f>>k;p.pads.resize(k);for(int q=0;q<k;q++){f>>p.pads[q].x>>p.pads[q].y>>p.pads[q].n;int n=p.pads[q].n;if(n>=0){np[n].push_back({i,q});if(find(p.nets.begin(),p.nets.end(),n)==p.nets.end())p.nets.push_back(n);}}}
 W.resize(M);for(auto&w:W)f>>w;int k;f>>k;prs.resize(k);for(int i=0;i<k;i++){auto&p=prs[i];f>>p.a>>p.pa>>p.b>>p.pb>>p.w;P[p.a].prs.push_back(i);P[p.b].prs.push_back(i);}f>>k;ko.resize(k);for(auto&q:ko)f>>q.s>>q.r.a>>q.r.b>>q.r.c>>q.r.d;
 rc.resize(N);off.resize(N);for(int i=0;i<N;i++){off[i]=NR;NR+=P[i].own.size()+P[i].opp.size();}for(int i=0;i<N;i++)upd(i);st1.assign(M,0);st2.assign(prs.size(),0);
 mt19937_64 g(seed);auto U=[&]{return (g()>>11)*(1.0/9007199254740992.0);};auto G=[&]{return sqrt(-2*log(U()+1e-300))*cos(6.283185307*U());};
 vector<int>mv;for(int i=0;i<N;i++)if(!P[i].fixed)mv.push_back(i);map<int,vector<int>>cl;for(int i:mv)cl[P[i].cls].push_back(i);
 double o,w;double L0=c>7?atof(v[7]):8,L1=c>8?atof(v[8]):250;total(L0,o,w);fprintf(stderr,"start wl %.1f ov %.2f\n",w,o);
 auto t0=chrono::steady_clock::now();double fr=0;long it=0;double T=T0,L=L0;double best=1e18;vector<array<double,4>>bs(N);
 auto save=[&](double cst){best=cst;for(int i=0;i<N;i++)bs[i]={P[i].x,P[i].y,(double)P[i].rot,(double)P[i].side};};
 while(true){if((it&1023)==0){fr=chrono::duration<double>(chrono::steady_clock::now()-t0).count()/secs;if(fr>=1)break;T=T0*pow(0.004,fr);L=L0*pow(L1/L0,min(1.,fr*1.15));if((it&0xfffff)==0&&fr>0.9){double cst=total(1000,o,w);if(cst<best)save(cst);}}it++;
  int i=mv[g()%mv.size()];Part old=P[i];int j=-1;Part oldj;double u=U();auto&C=cl[P[i].cls];
  double R0=max(0.05,8*pow(0.006,fr));
  if(u<0.27&&C.size()>1){do j=C[g()%C.size()];while(j==i);oldj=P[j];}
  else if(u<0.33){j=mv[g()%mv.size()];if(j==i||(P[j].side!=P[i].side&&(P[i].sides!=3||P[j].sides!=3))){j=-1;continue;}oldj=P[j];}
  double before;
  if(j>=0){before=local(i,j)+L*(ovl(i,j)+ovl(j,i)+edge(i)+edge(j));{double s=0;for(auto&a:rc[i])for(auto&b:rc[j])if(a.s==b.s)s+=ov(a.r,b.r,LANE);before+=L*s;}
   swap(P[i].x,P[j].x);swap(P[i].y,P[j].y);if(P[i].cls==P[j].cls)swap(P[i].rot,P[j].rot);swap(P[i].side,P[j].side);double z=U();if(z<.3&&P[i].rots.size()==4)P[i].rot=(P[i].rot+180)%360;if(z>.15&&z<.45&&P[j].rots.size()==4)P[j].rot=(P[j].rot+180)%360;
   if(P[i].x<P[i].x0||P[i].x>P[i].x1||P[i].y<P[i].y0||P[i].y>P[i].y1||P[j].x<P[j].x0||P[j].x>P[j].x1||P[j].y<P[j].y0||P[j].y>P[j].y1){P[i]=old;P[j]=oldj;continue;}}
  else{before=local(i,-1)+L*(ovl(i)+edge(i));auto&p=P[i];
   if(u<0.75){double s=U()<.5?R0:R0*.2;if(U()<.5)p.x+=G()*s;else if(U()<.5)p.y+=G()*s;else{p.x+=G()*s;p.y+=G()*s;}}
   else if(u<0.85){p.rot=p.rots[g()%p.rots.size()];if(U()<.5){p.x+=G()*R0*.3;p.y+=G()*R0*.3;}}
   else if(u<0.92&&p.sides==3){p.side^=1;p.x+=G()*R0*.5;p.y+=G()*R0*.5;}
   else{ // jump next to a connected pad
    double X,Y;if(p.prs.size()&&U()<.6){auto&q=prs[p.prs[g()%p.prs.size()]];if(q.a==i)padpos(P[q.b],q.pb,X,Y);else padpos(P[q.a],q.pa,X,Y);}else if(p.nets.size()){int n=p.nets[g()%p.nets.size()];auto&q=np[n][g()%np[n].size()];padpos(P[q.first],q.second,X,Y);}else continue;
    p.x=X+G()*2;p.y=Y+G()*2;if(p.sides==3&&U()<.5)p.side^=1;p.rot=p.rots[g()%p.rots.size()];}
   p.x=min(max(p.x,p.x0),p.x1);p.y=min(max(p.y,p.y0),p.y1);p.x=round(p.x*100)/100;p.y=round(p.y*100)/100;}
  upd(i);if(j>=0)upd(j);double after;
  if(j>=0){after=local(i,j)+L*(ovl(i,j)+ovl(j,i)+edge(i)+edge(j));double s=0;for(auto&a:rc[i])for(auto&b:rc[j])if(a.s==b.s)s+=ov(a.r,b.r,LANE);after+=L*s;}
  else after=local(i,-1)+L*(ovl(i)+edge(i));
  double d=after-before;if(d>0&&U()>=exp(-d/T)){P[i]=old;upd(i);if(j>=0){P[j]=oldj;upd(j);}}}
 {double cst=total(1000,o,w);if(cst<best)save(cst);}for(int i=0;i<N;i++){P[i].x=bs[i][0];P[i].y=bs[i][1];P[i].rot=bs[i][2];P[i].side=bs[i][3];upd(i);}total(1,o,w);
 ofstream q(v[2]);q<<"ref,side,x_mm,y_mm,angle_deg\n";for(auto&p:P)q<<p.ref<<","<<(p.side?"bottom":"top")<<","<<p.x<<","<<p.y<<","<<p.rot<<"\n";
 printf("seed %d wl %.1f ov %.3f it %.1fM ",seed,w,o,it/1e6);int n=0;for(int i=0;i<N&&n<8;i++)for(int j=i+1;j<N;j++){double s=0;for(auto&a:rc[i])for(auto&b:rc[j])if(a.s==b.s)s+=ov(a.r,b.r,LANE);if(s>0&&n++<8)printf("%s/%s:%.2f ",P[i].ref.c_str(),P[j].ref.c_str(),s);}puts("");}
