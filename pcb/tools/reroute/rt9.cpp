// Rule-driven two-layer router. 0 = F.Cu, 1 = B.Cu. Grid 0.05 mm, H/V/45 only, straight pad exits, bus bundling, via alignment.
// Phase 1: negotiated congestion. Phase 2: large neighbourhood search on the legal result.
// usage: rt9 in.txt out.txt seconds seed [start.txt]
#include <bits/stdc++.h>
using namespace std; typedef float F;
const F G=.05f,BW=58,BH=39,CLR=.15f,EDGE=.3f; const int NX=1161,NY=781,SZ=NX*NY,NK=5; const F HW[NK]={.075f,.1f,.125f,.15f,.25f}; const F VR=.225f; const int NB=NK+1; // class NK = via
const int DX[8]={1,1,0,-1,-1,-1,0,1},DY[8]={0,1,1,1,0,-1,-1,-1};
F CV=2.6f,CB=.55f,CT=1.2f,BUN=.72f,WRONG=1.25f,DIAG=1.04f,ALIGN=.7f; int MO=5,MD=4;
struct Net{string name;vector<int>cls;int grp,plane;vector<int>pads;};struct Pad{F x,y,w,h;int lay,net,rnd,dirs,cl;string id;};struct Zn{int net,lay;vector<array<F,2>>p;};
vector<Net>net;vector<Pad>pad;vector<Zn>zn;struct St{int net,lay;F a,b,c,d,w;};vector<St>stt;struct Sv{int net;F x,y,d;};vector<Sv>sv;struct Ko{int lay;F a,b,c,d;int kind;};vector<Ko>ko;
vector<short>sT[NB][2];vector<unsigned char>vPen;vector<char>no3;
inline int cl(int v,int a,int b){return v<a?a:v>b?b:v;}
void st(short&a,int n){if(a==-1)a=n;else if(a!=n)a=-2;}
F segd(F X,F Y,F a,F b,F c,F d){F vx=c-a,vy=d-b,L=vx*vx+vy*vy,t=L>0?max(0.f,min(1.f,((X-a)*vx+(Y-b)*vy)/L)):0;return hypotf(X-a-t*vx,Y-b-t*vy);}
bool inpoly(const Zn&z,F X,F Y){bool in=false;for(size_t i=0,j=z.p.size()-1;i<z.p.size();j=i++){F xi=z.p[i][0],yi=z.p[i][1],xj=z.p[j][0],yj=z.p[j][1];if((yi>Y)!=(yj>Y)&&X<(xj-xi)*(Y-yi)/(yj-yi)+xi)in=!in;}return in;}
F zd(const Zn&z,F X,F Y){if(inpoly(z,X,Y))return 0;F m=1e9;for(size_t i=0,j=z.p.size()-1;i<z.p.size();j=i++)m=min(m,segd(X,Y,z.p[i][0],z.p[i][1],z.p[j][0],z.p[j][1]));return m;}
F pd(const Pad&p,F x,F y){if(p.rnd){F r=min(p.w,p.h)/2,ex=p.w/2-r,ey=p.h/2-r,dx=max(0.f,fabsf(x-p.x)-ex),dy=max(0.f,fabsf(y-p.y)-ey);return max(0.f,hypotf(dx,dy)-r);}F dx=max(0.f,fabsf(x-p.x)-p.w/2),dy=max(0.f,fabsf(y-p.y)-p.h/2);return hypotf(dx,dy);}
void box(F a,F b,F c,F d,F r,function<void(int,F,F)>f){int x0=cl(floor((a-r)/G),0,NX-1),x1=cl(ceil((c+r)/G),0,NX-1),y0=cl(floor((b-r)/G),0,NY-1),y1=cl(ceil((d+r)/G),0,NY-1);for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++)f(y*NX+x,x*G,y*G);}
F rad(int b){return b<NK?HW[b]:VR;} const F eps=1e-3f;
void statics(){for(auto&a:sT)for(auto&q:a)q.assign(SZ,-1);vPen.assign(SZ,0);no3.assign(SZ,0);
 for(int y=0;y<NY;y++)for(int x=0;x<NX;x++){F e=min(min(x*G,BW-x*G),min(y*G,BH-y*G));for(int b=0;b<NB;b++)if(e<EDGE+rad(b)-eps)sT[b][0][y*NX+x]=sT[b][1][y*NX+x]=-2;}
 for(auto&p:pad)box(p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2,1,[&](int i,F X,F Y){F d=pd(p,X,Y);for(int l=0;l<2;l++){if(p.lay!=9&&p.lay!=l)continue;F c=p.net<0?.21f:CLR;int n=p.net<0?-2:p.net;for(int b=0;b<NB;b++)if(d<rad(b)+c-eps)st(sT[b][l][i],n);}
   if(d<VR+(p.lay==9?.1f:.06f)-eps)sT[NK][0][i]=sT[NK][1][i]=-2;});
 for(auto&q:stt)box(min(q.a,q.c),min(q.b,q.d),max(q.a,q.c),max(q.b,q.d),1,[&](int i,F X,F Y){F d=segd(X,Y,q.a,q.b,q.c,q.d)-q.w/2;for(int b=0;b<NB;b++)if(d<rad(b)+CLR-eps)st(sT[b][q.lay][i],q.net);});
 for(auto&v:sv)box(v.x,v.y,v.x,v.y,1.2,[&](int i,F X,F Y){F d=hypotf(X-v.x,Y-v.y)-v.d/2;for(int l=0;l<2;l++)for(int b=0;b<NB;b++)if(d<rad(b)+CLR-eps)st(sT[b][l][i],v.net);if(d<VR+.05f)sT[NK][0][i]=sT[NK][1][i]=-2;});
 for(auto&z:zn){F a=1e9,b=1e9,c=-1e9,d=-1e9;for(auto&p:z.p)a=min(a,p[0]),c=max(c,p[0]),b=min(b,p[1]),d=max(d,p[1]);box(a,b,c,d,1,[&](int i,F X,F Y){F e=zd(z,X,Y);if(z.lay<2){for(int q=0;q<NB;q++)if(e<rad(q)+CLR-eps)st(sT[q][z.lay][i],z.net);}else{if(e<VR+.2f){no3[i]=1;vPen[i]=max<int>(vPen[i],net[z.net].name=="GND"?60:12);}}});}
 for(auto&k:ko)box(k.a,k.b,k.c,k.d,k.kind==2?0:.5,[&](int i,F X,F Y){F d=k.kind==2?0:hypotf(max(0.f,max(k.a-X,X-k.c)),max(0.f,max(k.b-Y,Y-k.d)));if(k.kind==2){if(hypotf(X-(k.a+k.c)/2,Y-(k.b+k.d)/2)>(k.c-k.a)/2)return;for(int l=0;l<2;l++)for(int b=0;b<NB;b++)sT[b][l][i]=-2;return;}
   if(d<VR){if(k.kind==3){st(sT[NK][0][i],0);st(sT[NK][1][i],0);}else sT[NK][0][i]=sT[NK][1][i]=-2;}for(int b=0;b<NK;b++)if(d<HW[b]){short&s=sT[b][k.lay][i];if(s==-1)s=0;else if(s!=0)s=-2;}});}
// ---------------------------------------------------------------- entities
struct Vx{int l,x,y;};struct Conn{int k;vector<Vx>v;int pa,pb;};// pa/pb pad ids or -1
struct Ent{int n,pad;vector<Conn>c;vector<int>tl[NB][2];vector<array<int,2>>vias;F cost=0;bool ok=false;};
vector<Ent>en;vector<unsigned char>cn[3][NB][2];vector<unsigned char>hh;vector<unsigned short>cen[2];vector<unsigned char>cdm[2];vector<unsigned char>rowb;vector<F>hist[2];
vector<int>mark;int mk=0;vector<array<int,2>>disc[NB][NB],hd;
void initd(){for(int a=0;a<NB;a++)for(int b=0;b<NB;b++){F R=rad(a)+rad(b)+CLR-eps;int r=ceil(R/G);for(int y=-r;y<=r;y++)for(int x=-r;x<=r;x++)if(hypotf(x*G,y*G)<R)disc[a][b].push_back({x,y});}for(int y=-10;y<=10;y++)for(int x=-10;x<=10;x++)if(hypotf(x*G,y*G)<.5f-eps)hd.push_back({x,y});}
int dirOf(int dx,int dy){dx=(dx>0)-(dx<0);dy=(dy>0)-(dy<0);for(int d=0;d<8;d++)if(DX[d]==dx&&DY[d]==dy)return d;return 8;}
template<class T>void walk(const Conn&c,T f){for(size_t i=0;i+1<c.v.size();i++){auto&a=c.v[i];auto&b=c.v[i+1];if(a.l!=b.l)continue;int d=dirOf(b.x-a.x,b.y-a.y),n=max(abs(b.x-a.x),abs(b.y-a.y));for(int s=(i&&c.v[i-1].l==a.l)?1:0;s<=n;s++)f(a.l,a.x+DX[d]*s,a.y+DY[d]*s,d);}}
const int RB=50;// alignment reach, cells
void addv(int x,int y,int s){for(auto&h:hd){int X=x+h[0],Y=y+h[1];if(X>=0&&Y>=0&&X<NX&&Y<NY)hh[Y*NX+X]+=s;}for(int t=-RB;t<=RB;t++){if(abs(t)<9)continue;if(x+t>=0&&x+t<NX)rowb[y*NX+x+t]+=s;if(y+t>=0&&y+t<NY)rowb[(y+t)*NX+x]+=s;}}
void occupy(int e){Ent&r=en[e];int pl=net[r.n].plane;r.vias.clear();for(auto&c:r.c)for(size_t i=0;i+1<c.v.size();i++)if(c.v[i].l!=c.v[i+1].l)r.vias.push_back({c.v[i].x,c.v[i].y});
 for(int b=0;b<NB;b++)for(int l=0;l<2;l++){mk++;auto&L=r.tl[b][l];L.clear();auto put=[&](int x,int y,int a){for(auto&d:disc[a][b]){int X=x+d[0],Y=y+d[1];if(X<0||Y<0||X>=NX||Y>=NY)continue;int i=Y*NX+X;if(mark[i]!=mk){mark[i]=mk;L.push_back(i);}}};
  for(auto&c:r.c)walk(c,[&](int q,int x,int y,int){if(q==l)put(x,y,c.k);});for(auto&v:r.vias)put(v[0],v[1],NK);for(int i:L){cn[0][b][l][i]++;if(pl)cn[pl][b][l][i]++;}}
 for(auto&v:r.vias)addv(v[0],v[1],1);if(!pl)for(auto&c:r.c)walk(c,[&](int l,int x,int y,int d){int i=y*NX+x;cen[l][i]=e+1;cdm[l][i]=1<<(d&3);});}
void release(int e){Ent&r=en[e];int pl=net[r.n].plane;for(int b=0;b<NB;b++)for(int l=0;l<2;l++){for(int i:r.tl[b][l]){cn[0][b][l][i]--;if(pl)cn[pl][b][l][i]--;}r.tl[b][l].clear();}for(auto&v:r.vias)addv(v[0],v[1],-1);r.vias.clear();
 for(auto&c:r.c)walk(c,[&](int l,int x,int y,int){int i=y*NX+x;if(cen[l][i]==e+1)cen[l][i]=0;});}
// ---------------------------------------------------------------- search
struct Sx{F g;int par,stp;};vector<Sx>sx;int sk=0;F HWT=1;int NIT=40;long PL=5000000;vector<unsigned short>gm;vector<F>gc;vector<int>gt;
F PS=1e9f;bool hard=true;int cur=-1;
inline int dynT(int b,int l,int i,int pl){return cn[0][b][l][i]-(pl?cn[pl][b][l][i]:0);}
struct Ctx{int n,pl,g,k;vector<array<int,2>>*own;};
inline F stepc(const Ctx&c,int l,int i,int d){short s=sT[c.k][l][i];if(s!=-1&&s!=c.n)return -1;int o=dynT(c.k,l,i,c.pl);if(o&&hard)return -1;
 F w=(d&1)?1.41421356f*G*DIAG:G*(((d&3)==0)==(l==0)?1.f:WRONG);
 if(c.g){int x=i%NX,y=i/NX,px,py;if(d&1){px=DX[d]*5;py=-DY[d]*5;if(DX[d]==DY[d]){px=5;py=-5;}else{px=5;py=5;}}else{px=(d&3)==0?0:7;py=(d&3)==0?7:0;}
  for(int s2=-1;s2<=1;s2+=2){int X=x+s2*px,Y=y+s2*py;if(X<0||Y<0||X>=NX||Y>=NY)continue;int j=Y*NX+X,e=cen[l][j];if(e&&e-1!=cur&&net[en[e-1].n].grp==c.g&&(cdm[l][j]&(1<<(d&3)))){w*=BUN;break;}}}
 if(o)w+=G*(PS*min(o,3)+hist[l][i]);else if(!hard)w+=G*.25f*hist[l][i];return w;}
inline F viac(const Ctx&c,int i){for(int l=0;l<2;l++){short s=sT[NK][l][i];if(s!=-1&&s!=c.n)return -1;}if(hh[i]&&hard)return -1;if(c.pl==2&&no3[i])return -1;int o=0;for(int l=0;l<2;l++)o+=dynT(NK,l,i,c.pl);if(o&&hard)return -1;
 int x=i%NX,y=i/NX;for(auto&v:*c.own)if(hypotf(v[0]-x,v[1]-y)*G<.5f-eps)return -1;
 F w=CV*(c.pl?.45f:1)+vPen[i]*.1f*(c.pl==2?0:1);if(rowb[i])w-=ALIGN;if(x%5||y%5)w+=.12f;if(o||hh[i])w+=.5f*PS*(min(o,3)+(hh[i]>0))+.5f*(hist[0][i]+hist[1][i]);return w;}
struct Src{int l,x,y,d;F c;int tag;};struct Goal{int l,x,y;int mask;F c;int tag;};
struct Q{F f;int s;bool operator<(const Q&o)const{return f>o.f;}};
struct Bx{F a,b,c,d;};
// returns path vertices from source to goal, cost
bool astar(const Ctx&c,vector<Src>&src,vector<Goal>&goal,bool viaGoal,vector<Bx>&hb,vector<Vx>&out,F&cost,int&stag,int&gtag,F win=9){
 sk++;gt.clear();for(auto&g:goal){int i=g.l*SZ+g.y*NX+g.x;if(!gm[i]){gt.push_back(i);gc[i]=g.c;}gm[i]|=g.mask;gc[i]=min(gc[i],g.c);}
 F wx0=1e9,wy0=1e9,wx1=-1e9,wy1=-1e9;for(auto&s:src)wx0=min(wx0,s.x*G),wx1=max(wx1,s.x*G),wy0=min(wy0,s.y*G),wy1=max(wy1,s.y*G);for(auto&b:hb)wx0=min(wx0,b.a),wy0=min(wy0,b.b),wx1=max(wx1,b.c),wy1=max(wy1,b.d);
 int X0=cl((wx0-win)/G,0,NX-1),X1=cl((wx1+win)/G,0,NX-1),Y0=cl((wy0-win)/G,0,NY-1),Y1=cl((wy1+win)/G,0,NY-1);
 F hf=c.g?.86f:1.f;auto H=[&](int x,int y)->F{if(viaGoal)return 0;F m=1e9;F X=x*G,Y=y*G;for(auto&b:hb){F dx=max(0.f,max(b.a-X,X-b.c)),dy=max(0.f,max(b.b-Y,Y-b.d));F h=max(dx,dy)+.41421f*min(dx,dy);if(h<m)m=h;}return m*hf;};
 static vector<vector<int>>bq(40000);static int hi=0;for(int i=0;i<=hi;i++)bq[i].clear();hi=0;int lo=0;const F BS=48;int gl=0;for(auto&g:goal)gl|=1<<g.l;F lv[2]={(gl&1)?0:CV-ALIGN,(gl&2)?0:CV-ALIGN};if(viaGoal)lv[0]=lv[1]=0;
 auto push=[&](int s,F g,int p){Sx&q=sx[s];if(q.stp!=sk||g<q.g-1e-6f){q.stp=sk;q.g=g;q.par=p;int n=s/9,l=n/SZ,i=n%SZ;int b=min<int>(39999,(g+H(i%NX,i/NX)*HWT+lv[l])*BS);bq[b].push_back(s);if(b>hi)hi=b;if(b<lo)lo=b;}};
 for(auto&s:src){int i=s.y*NX+s.x;F w=stepc(c,s.l,i,s.d<8?s.d:0);if(w<0)continue;push((s.l*SZ+i)*9+s.d,s.c+(hard?0:w),-2);}
 F best=1e9;int bs=-1;long pops=0;lo=0;
 for(;;){while(lo<=hi&&bq[lo].empty())lo++;if(lo>hi||lo/BS>=best)break;int s=bq[lo].back();bq[lo].pop_back();int d=s%9,n=s/9,l=n/SZ,i=n%SZ,x=i%NX,y=i/NX;F g=sx[s].g;if((g+H(x,y)*HWT+lv[l])*BS<lo-1)continue;if(++pops>PL)break;
  if(!viaGoal&&gm[n]){if((d<8&&(gm[n]>>d&1))||(gm[n]&256)){F v=g+gc[n];if(v<best){best=v;bs=s;}}}
  if(d<8||viaGoal){F v=viac(c,i);if(v>=0){if(viaGoal){if(g+v<best){best=g+v;bs=s;}}else push(((1-l)*SZ+i)*9+8,g+v,s);}}
  auto run=[&](int nd,int m,F add){F w=0;int X=x,Y=y;for(int r=0;r<m;r++){X+=DX[nd];Y+=DY[nd];if(X<X0||Y<Y0||X>X1||Y>Y1)return;F z=stepc(c,l,Y*NX+X,nd);if(z<0)return;w+=z;}push((l*SZ+Y*NX+X)*9+nd,g+w+add,s);};
  if(d<8){run(d,1,0);for(int e:{(d+1)&7,(d+7)&7})run(e,e&1?MD:MO,CB);}else for(int e=0;e<8;e++)run(e,e&1?MD:MO,0);}
 for(int i:gt)gm[i]=0;if(bs<0)return false;
 cost=best;out.clear();vector<int>ss;for(int s=bs;s>=0;s=sx[s].par)ss.push_back(s);reverse(ss.begin(),ss.end());
 auto P=[&](int s){int n=s/9;return Vx{n/SZ,n%SZ%NX,n%SZ/NX};};for(int s:ss){Vx v=P(s);while(out.size()>=2){auto&a=out[out.size()-2];auto&b=out.back();if(a.l==b.l&&b.l==v.l&&dirOf(b.x-a.x,b.y-a.y)==dirOf(v.x-b.x,v.y-b.y))out.pop_back();else break;}if(out.empty()||out.back().l!=v.l||out.back().x!=v.x||out.back().y!=v.y)out.push_back(v);}
 if(viaGoal){Vx v=out.back();v.l=1-v.l;out.push_back(v);}
 stag=gtag=-1;for(auto&s:src)if(s.l==out[0].l&&s.x==out[0].x&&s.y==out[0].y)stag=s.tag;Vx L=out.back();for(auto&g:goal)if(g.l==L.l&&g.x==L.x&&g.y==L.y)gtag=max(gtag,g.tag);return true;}
struct Ex{int l,x,y,d;F len;};vector<vector<Ex>>ex;
void exits(){ex.assign(pad.size(),{});for(size_t i=0;i<pad.size();i++){auto&p=pad[i];if(p.net<0)continue;for(int d=0;d<8;d++)if(p.dirs>>d&1){F dl=(d&1)?hypotf(1,1):1;F t;if(p.rnd)t=min(p.w,p.h)/2+.05f;else if(d&1)t=min(p.w,p.h)/2*1.4142f+.05f;else t=((d&3)==0?p.w:p.h)/2+.06f;
  F X=p.x+DX[d]*t/dl,Y=p.y+DY[d]*t/dl;int x,y;int cx=lround(p.x/G),cy=lround(p.y/G);if(d&1){int s=ceil(t/dl/G-1e-3);x=cx+DX[d]*s;y=cy+DY[d]*s;}else{x=DX[d]>0?ceil(X/G-1e-3):DX[d]<0?floor(X/G+1e-3):cx;y=DY[d]>0?ceil(Y/G-1e-3):DY[d]<0?floor(Y/G+1e-3):cy;}
  if(x<0||y<0||x>=NX||y>=NY)continue;for(int l=0;l<2;l++)if(p.lay==9||p.lay==l)ex[i].push_back({l,x,y,d,hypotf(x*G-p.x,y*G-p.y)});}}}
mt19937 rng;F rnd(){return uniform_real_distribution<F>(0,1)(rng);}
struct Cz{int l,x,y;};vector<vector<vector<Cz>>>cz;// net -> cluster -> interior nodes of its power copper
bool routeEnt(int e){Ent&r=en[e];r.c.clear();r.ok=false;r.cost=0;cur=e;Net&N=net[r.n];vector<array<int,2>>own;Ctx c{r.n,N.plane,N.grp,N.cls[0],&own};
 if(r.pad>=0){Pad&p=pad[r.pad];for(int k:N.cls){if(HW[k]*2>min(p.w,p.h)+.01f&&k!=N.cls.back())continue;c.k=k;vector<Src>s;for(auto&x:ex[r.pad])s.push_back({x.l,x.x,x.y,x.d,x.len,r.pad});vector<Goal>g;vector<Bx>h;vector<Vx>o;F w;int a,b;if(astar(c,s,g,true,h,o,w,a,b,4)){r.c.push_back({k,o,r.pad,-1});r.cost=w;r.ok=true;return true;}}return false;}
 // tree growth over clusters
 map<int,vector<int>>cls;for(int p:N.pads)cls[pad[p].cl].push_back(p);vector<vector<int>>C;vector<int>cid;for(auto&q:cls){C.push_back(q.second);cid.push_back(q.first);}int m=C.size();if(m<2){r.ok=true;return true;}
 vector<char>in(m,0);int root=rng()%m;for(int i=0;i<m;i++)if(cz[r.n].size()>(size_t)cid[i]&&cz[r.n][cid[i]].size())root=i;in[root]=1;vector<int>tp=C[root];vector<Conn>&T=r.c;auto dist=[&](int a){F b=1e9;for(int p:C[a]){for(int q:tp){F dx=fabsf(pad[p].x-pad[q].x),dy=fabsf(pad[p].y-pad[q].y);b=min(b,max(dx,dy)+.41f*min(dx,dy));}for(auto&t:T)for(auto&v:t.v){F dx=fabsf(pad[p].x-v.x*G),dy=fabsf(pad[p].y-v.y*G);b=min(b,max(dx,dy)+.41f*min(dx,dy));}}return b;};
 for(int step=1;step<m;step++){int bi=-1;F bd=1e9;for(int i=0;i<m;i++)if(!in[i]){F d=dist(i)*(1+.5f*rnd());if(d<bd)bd=d,bi=i;}
  vector<Goal>g;vector<Bx>h;for(int p:tp)for(auto&x:ex[p]){g.push_back({x.l,x.x,x.y,1<<((x.d+4)&7),x.len,p});h.push_back({x.x*G,x.y*G,x.x*G,x.y*G});}
  if(cz[r.n].size()>(size_t)cid[root]){auto&z=cz[r.n][cid[root]];if(z.size()){Bx b{1e9,1e9,-1e9,-1e9};for(auto&q:z){g.push_back({q.l,q.x,q.y,256,.1f,-1});b.a=min(b.a,q.x*G);b.c=max(b.c,q.x*G);b.b=min(b.b,q.y*G);b.d=max(b.d,q.y*G);}h.push_back(b);}}
  for(auto&t:T)for(size_t i=0;i+1<t.v.size();i++){auto a=t.v[i],b=t.v[i+1];if(a.l!=b.l){for(int l=0;l<2;l++)g.push_back({l,a.x,a.y,256,.3f,-1});}else{int d=dirOf(b.x-a.x,b.y-a.y),n=max(abs(b.x-a.x),abs(b.y-a.y));for(int s=3;s<=n-3;s++)g.push_back({a.l,a.x+DX[d]*s,a.y+DY[d]*s,(1<<((d+2)&7))|(1<<((d+6)&7)),CT,-1});}h.push_back({min(a.x,b.x)*G,min(a.y,b.y)*G,max(a.x,b.x)*G,max(a.y,b.y)*G});}
  if(h.size()>24){Bx b{1e9,1e9,-1e9,-1e9};for(auto&q:h)b={min(b.a,q.a),min(b.b,q.b),max(b.c,q.c),max(b.d,q.d)};h={b};}
  bool done=false;F bw=1e9;Conn bc;for(int k:N.cls){c.k=k;vector<Src>s;for(int p:C[bi])for(auto&x:ex[p])s.push_back({x.l,x.x,x.y,x.d,x.len,p});vector<Vx>o;F w;int a,b;if(astar(c,s,g,false,h,o,w,a,b)){bc={k,o,a,b};bw=w;done=true;break;}}
  if(!done)return false;r.cost+=bw;T.push_back(bc);for(size_t i=0;i+1<bc.v.size();i++)if(bc.v[i].l!=bc.v[i+1].l)own.push_back({bc.v[i].x,bc.v[i].y});in[bi]=1;tp.insert(tp.end(),C[bi].begin(),C[bi].end());}
 r.ok=true;return true;}
F evalc(int e){// cost of the present route in the present surroundings
 Ent&r=en[e];if(!r.ok)return 200;cur=e;vector<array<int,2>>own;Net&N=net[r.n];Ctx c{r.n,N.plane,N.grp,0,&own};bool h=hard;F ps=PS;hard=false;PS=0;F w=0;for(auto&t:r.c){c.k=t.k;for(size_t i=0;i+1<t.v.size();i++){auto a=t.v[i],b=t.v[i+1];if(a.l!=b.l){int j=a.y*NX+a.x;int o=0;(void)o;w+=max(0.f,viac(c,j));}else{int d=dirOf(b.x-a.x,b.y-a.y),n=max(abs(b.x-a.x),abs(b.y-a.y));for(int s=1;s<=n;s++){F z=stepc(c,a.l,(a.y+DY[d]*s)*NX+a.x+DX[d]*s,d);w+=max(0.f,z);}if(i&&t.v[i-1].l==a.l)w+=CB;}}
   if(t.pb<0&&r.pad<0)w+=CT*.7f;}hard=h;PS=ps;return w;}
bool clash(int a,int b){// do two routed entities collide
 for(int k=0;k<NB;k++);Ent&A=en[a];Ent&Bn=en[b];if(A.n==Bn.n&&net[A.n].plane==0)return false;bool same=A.n==Bn.n;for(auto&v:A.vias)for(auto&u:Bn.vias)if(hypotf(v[0]-u[0],v[1]-u[1])*G<(same?.5f:.6f)-eps)return true;if(same)return false;
 for(int l=0;l<2;l++){for(auto&t:A.c){bool hit=false;mk++;for(int i:Bn.tl[t.k][l])mark[i]=mk;walk(t,[&](int q,int x,int y,int){if(q==l&&mark[y*NX+x]==mk)hit=true;});if(hit)return true;}mk++;for(int i:Bn.tl[NK][l])mark[i]=mk;for(auto&v:A.vias)if(mark[v[1]*NX+v[0]]==mk)return true;}return false;}
bool bbox(int a,int b){auto f=[&](int e,int*q){q[0]=q[1]=1e9;q[2]=q[3]=-1e9;for(auto&c:en[e].c)for(auto&v:c.v){q[0]=min(q[0],v.x);q[1]=min(q[1],v.y);q[2]=max(q[2],v.x);q[3]=max(q[3],v.y);}};int p[4],q[4];f(a,p);f(b,q);return p[0]-16<q[2]&&q[0]-16<p[2]&&p[1]-16<q[3]&&q[1]-16<p[3];}
vector<int>conflicts(int e){vector<int>o;for(size_t i=0;i<en.size();i++)if((int)i!=e&&en[i].c.size()&&bbox(e,i)&&clash(e,i))o.push_back(i);return o;}
void dump(const char*f){ofstream o(f);for(size_t e=0;e<en.size();e++){Ent&r=en[e];for(auto&c:r.c){o<<"C "<<e<<' '<<r.n<<' '<<r.pad<<' '<<HW[c.k]*2<<' '<<c.pa<<' '<<c.pb<<' '<<c.v.size();for(auto&v:c.v)o<<' '<<v.l<<' '<<v.x<<' '<<v.y;o<<'\n';}}}
int main(int ac,char**av){ifstream f(av[1]);double secs=atof(av[3]);rng.seed(atoi(av[4]));string t;while(f>>t){
  if(t=="N"){Net n;int i,k;f>>i>>n.name>>n.grp>>n.plane>>k;while(k--){int c;f>>c;n.cls.push_back(c);}net.push_back(n);}
  else if(t=="P"){Pad p;f>>p.net>>p.lay>>p.x>>p.y>>p.w>>p.h>>p.rnd>>p.dirs>>p.cl>>p.id;if(p.net>=0)net[p.net].pads.push_back(pad.size());pad.push_back(p);}
  else if(t=="T"){St s;f>>s.net>>s.lay>>s.a>>s.b>>s.c>>s.d>>s.w;stt.push_back(s);}else if(t=="V"){Sv s;f>>s.net>>s.x>>s.y>>s.d;sv.push_back(s);}
  else if(t=="Z"){Zn z;int k;f>>z.net>>z.lay>>k;while(k--){F a,b;f>>a>>b;z.p.push_back({a,b});}zn.push_back(z);}
  else if(t=="K"){Ko k;f>>k.lay>>k.a>>k.b>>k.c>>k.d>>k.kind;ko.push_back(k);}
  else if(t=="E"){int p,n;f>>n>>p;Ent e;e.n=n;e.pad=p;en.push_back(e);}else if(t=="O"){string k;F v;f>>k>>v;if(k=="CV")CV=v;if(k=="CB")CB=v;if(k=="CT")CT=v;if(k=="BUN")BUN=v;if(k=="WRONG")WRONG=v;if(k=="ALIGN")ALIGN=v;if(k=="NIT")NIT=v;}}
 statics();initd();exits();mark.assign(SZ,0);for(auto&a:cn)for(auto&b:a)for(auto&c:b)c.assign(SZ,0);hh.assign(SZ,0);rowb.assign(SZ,0);for(int l=0;l<2;l++)cen[l].assign(SZ,0),cdm[l].assign(SZ,0),hist[l].assign(SZ,0);sx.assign((size_t)SZ*18,Sx{0,0,0});gm.assign(SZ*2,0);gc.assign(SZ*2,0);
 cz.resize(net.size());for(auto&z:zn)if(z.lay<2&&!net[z.net].plane){int c=-1;for(int p:net[z.net].pads)if((pad[p].lay==9||pad[p].lay==z.lay)&&inpoly(z,pad[p].x,pad[p].y))c=pad[p].cl;if(c<0)continue;if((int)cz[z.net].size()<=c)cz[z.net].resize(c+1);F a=1e9,b=1e9,cc=-1e9,d=-1e9;for(auto&p:z.p)a=min(a,p[0]),cc=max(cc,p[0]),b=min(b,p[1]),d=max(d,p[1]);box(a,b,cc,d,0,[&](int i,F X,F Y){if(i%NX%2||i/NX%2)return;if(!inpoly(z,X,Y))return;F e=1e9;for(size_t q=0,j=z.p.size()-1;q<z.p.size();j=q++)e=min(e,segd(X,Y,z.p[q][0],z.p[q][1],z.p[j][0],z.p[j][1]));if(e>.12f&&e<.3f)cz[z.net][c].push_back({z.lay,i%NX,i/NX});});}
 for(auto&v:sv)addv(lround(v.x/G),lround(v.y/G),1);
 auto T0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-T0).count();};int n=en.size();vector<int>ord(n);iota(ord.begin(),ord.end(),0);
 if(ac>5){ifstream g(av[5]);string s;while(g>>s){int e,nn,p,k;F w;Conn c;g>>e>>nn>>p>>w>>c.pa>>c.pb>>k;c.k=0;for(int i=0;i<NK;i++)if(fabs(HW[i]*2-w)<.01)c.k=i;while(k--){Vx v;g>>v.l>>v.x>>v.y;c.v.push_back(v);}en[e].c.push_back(c);en[e].ok=true;}for(int e=0;e<n;e++)if(en[e].c.size())occupy(e);}
 else{hard=false;PS=1.f;HWT=1.25f;vector<char>bd(n,1);for(int it=0;it<NIT;it++){shuffle(ord.begin(),ord.end(),rng);int bad=0,fail=0;for(int e:ord){if(it>2&&!bd[e]&&rnd()>.08)continue;release(e);if(!routeEnt(e)){fail++;if(!it)printf("static fail %s %s\n",net[en[e].n].name.c_str(),en[e].pad>=0?pad[en[e].pad].id.c_str():"");en[e].c.clear();}occupy(e);}
   vector<char>b(n,0);for(int e=0;e<n;e++){bool x=false;Ent&r=en[e];int pl=net[r.n].plane;for(auto&c:r.c)walk(c,[&](int l,int x2,int y,int){int i=y*NX+x2;int o=cn[0][c.k][l][i]-(pl?cn[pl][c.k][l][i]:1);if(o>0){x=true;hist[l][i]+=.8f;}});for(auto&v:r.vias){int i=v[1]*NX+v[0];for(int l=0;l<2;l++){int o=cn[0][NK][l][i]-(pl?cn[pl][NK][l][i]:1);if(o>0){x=true;hist[l][i]+=3;}}if(hh[i]>1){x=true;hist[0][i]+=3;}}if(x)bad++;}
   F tot=0;int V=0;for(auto&r:en)tot+=r.cost,V+=r.vias.size();printf("it %d bad %d fail %d cost %.0f vias %d t %.0f\n",it,bad,fail,tot,V,el());fflush(stdout);dump(av[2]);for(int e=0;e<n;e++)bd[e]=b[e]||!en[e].ok;PS=min(PS*1.22f,30.f);if(!bad&&!fail)break;}
  auto nm=[&](int e){return net[en[e].n].name+(en[e].pad>=0?"("+pad[en[e].pad].id+")":"");};map<pair<int,int>,vector<array<F,3>>>cp;for(int e=0;e<n;e++)for(int w:conflicts(e))if(e<w){array<F,3>p{0,0,0};for(auto&c:en[e].c)walk(c,[&](int l,int x,int y,int){for(auto&d:en[w].c)walk(d,[&](int l2,int x2,int y2,int){if(l==l2&&hypotf(x-x2,y-y2)<5)p={l*1.f,x*G,y*G};});});for(auto&v:en[e].vias)for(auto&d:en[w].c)walk(d,[&](int l2,int x2,int y2,int){if(hypotf(v[0]-x2,v[1]-y2)<9)p={l2*1.f,v[0]*G,v[1]*G};});for(auto&v:en[w].vias)for(auto&d:en[e].c)walk(d,[&](int l2,int x2,int y2,int){if(hypotf(v[0]-x2,v[1]-y2)<9)p={l2*1.f,v[0]*G,v[1]*G};});cp[{e,w}].push_back(p);}
  for(auto&q:cp)printf("clash %s | %s  %s %.1f,%.1f\n",nm(q.first.first).c_str(),nm(q.first.second).c_str(),q.second[0][0]?"B":"F",q.second[0][1],q.second[0][2]);fflush(stdout);if(secs<=0)return 0;
  // drop whatever still collides, the search below re-inserts it
  hard=true;for(int e=0;e<n;e++){while(true){auto c=conflicts(e);if(c.empty())break;int w=e;for(int x:c)if(en[x].cost<en[w].cost)w=x;release(w);en[w].c.clear();en[w].ok=false;occupy(w);if(w==e)break;}}}
 HWT=1.05f;for(auto&h:hist)fill(h.begin(),h.end(),0);hard=true;double t0=el();long it=0,acc=0;F tot=0;for(int e=0;e<n;e++)tot+=evalc(e);double lastp=t0;
 while(el()-t0<secs){it++;double fr=(el()-t0)/secs;F T=.6f*(1-fr)*(1-fr)+.01f;vector<int>dead;for(int e=0;e<n;e++)if(!en[e].ok)dead.push_back(e);int e;if(dead.size()&&rnd()<.6)e=dead[rng()%dead.size()];else e=rng()%n;if(en[e].pad>=0&&en[e].ok&&rnd()<.6){it--;continue;}
  vector<int>S{e};map<int,Ent>old;auto save=[&](int q){if(!old.count(q)){old[q]=en[q];}};F before=0;before+=evalc(e);save(e);release(e);en[e].c.clear();
  // sometimes free a few neighbours as well
  if(rnd()<.35&&old[e].c.size()){auto&c=old[e].c[rng()%old[e].c.size()];auto v=c.v[rng()%c.v.size()];vector<pair<F,int>>nb;for(int q=0;q<n;q++)if(q!=e&&en[q].c.size()){F b=1e9;for(auto&d:en[q].c)for(size_t i=0;i+1<d.v.size();i++)b=min(b,segd(v.x,v.y,d.v[i].x,d.v[i].y,d.v[i+1].x,d.v[i+1].y));if(b*G<2.5)nb.push_back({b,q});}shuffle(nb.begin(),nb.end(),rng);int k=1+rng()%4;for(int i=0;i<k&&i<(int)nb.size();i++){int q=nb[i].second;before+=evalc(q);save(q);release(q);en[q].c.clear();S.push_back(q);}}
  bool ok=true;hard=false;PS=1.5f+4*rnd()*rnd()*4;if(dead.size()&&!old[e].ok)PS*=.5f;ok=routeEnt(e);hard=true;if(!ok)en[e].c.clear();occupy(e);if(ok){auto c=conflicts(e);if(c.size()>7)ok=false;else for(int q:c){before+=evalc(q);save(q);release(q);en[q].c.clear();en[q].ok=false;S.push_back(q);}}
  if(ok){vector<int>R(S.begin()+1,S.end());shuffle(R.begin(),R.end(),rng);int depth=0;for(size_t i=0;i<R.size()&&ok;i++){int q=R[i];if(!routeEnt(q)){
      // one level of ejection for a dead end
      if(++depth>5||!old.count(q)){ok=false;break;}hard=false;PS=6;bool r=routeEnt(q);hard=true;if(!r){en[q].c.clear();ok=false;break;}occupy(q);auto c=conflicts(q);if(c.size()>3){ok=false;break;}for(int w:c){if(!old.count(w)){before+=evalc(w);save(w);}release(w);en[w].c.clear();en[w].ok=false;R.push_back(w);}}
     else occupy(q);}}
  F after=0;if(ok)for(auto&o:old)after+=evalc(o.first);int d0=0,d1=0;for(auto&o:old){d0+=!o.second.ok;d1+=!en[o.first].ok;}if(ok&&d1>d0)ok=false;
  if(ok&&(d1<d0||after<before-T*log(rnd()+1e-9f)*1.f)){acc++;tot+=after-before;}
  else{for(auto&o:old){release(o.first);}for(auto&o:old){en[o.first].c=o.second.c;en[o.first].ok=o.second.ok;en[o.first].cost=o.second.cost;for(int b=0;b<NB;b++)for(int l=0;l<2;l++)en[o.first].tl[b][l].clear();en[o.first].vias.clear();if(en[o.first].c.size())occupy(o.first);}}
  if(el()-lastp>20){lastp=el();int V=0,D=0;double L=0;int B=0;F tt=0;for(int q=0;q<n;q++){V+=en[q].vias.size();D+=!en[q].ok;tt+=evalc(q);for(auto&c:en[q].c)for(size_t i=0;i+1<c.v.size();i++){L+=hypot(c.v[i].x-c.v[i+1].x,c.v[i].y-c.v[i+1].y)*G;if(i&&c.v[i-1].l==c.v[i].l&&c.v[i].l==c.v[i+1].l)B++;}}
   printf("t %.0f it %ld acc %ld open %d cost %.0f vias %d len %.0f bends %d\n",el(),it,acc,D,tt,V,L,B);if(D<6)for(int q=0;q<n;q++)if(!en[q].ok)printf("  open %s %s\n",net[en[q].n].name.c_str(),en[q].pad>=0?pad[en[q].pad].id.c_str():"");fflush(stdout);dump(av[2]);}}
 dump(av[2]);}
