#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <pthread.h>
typedef struct{float a[3],e1[3],e2[3];}Tr;typedef struct{float mn[3],mx[3];int l,r,s,n;}Nd;
static float*V;static Tr*tr;static int*id;static float(*cen)[3];static Nd*nd;static int nn=0,N;
static int bld(int s,int e){int k=nn++;Nd*q=nd+k;float cm[3]={1e9,1e9,1e9},cx[3]={-1e9,-1e9,-1e9};for(int i=0;i<3;i++){q->mn[i]=1e9;q->mx[i]=-1e9;}
 for(int i=s;i<e;i++)for(int j=0;j<3;j++){for(int v=0;v<3;v++){float x=V[id[i]*9+v*3+j];if(x<q->mn[j])q->mn[j]=x;if(x>q->mx[j])q->mx[j]=x;}float c=cen[id[i]][j];if(c<cm[j])cm[j]=c;if(c>cx[j])cx[j]=c;}
 if(e-s<=4){q->s=s;q->n=e-s;return k;}q->n=0;int a=0;for(int j=1;j<3;j++)if(cx[j]-cm[j]>cx[a]-cm[a])a=j;float m=(cm[a]+cx[a])/2;int i=s,j=e-1;while(i<=j){if(cen[id[i]][a]<m)i++;else{int t=id[i];id[i]=id[j];id[j]=t;j--;}}if(i==s||i==e)i=(s+e)/2;int l=bld(s,i),r=bld(i,e);nd[k].l=l;nd[k].r=r;return k;}
static float hit(const float*o,const float*d,float tm){float iv[3]={1/d[0],1/d[1],1/d[2]};int st[64],sp=0;st[sp++]=0;while(sp){Nd*q=nd+st[--sp];float t0=1e-3,t1=tm;for(int j=0;j<3;j++){float a=(q->mn[j]-o[j])*iv[j],b=(q->mx[j]-o[j])*iv[j];if(a>b){float t=a;a=b;b=t;}if(a>t0)t0=a;if(b<t1)t1=b;}if(t0>t1)continue;
 if(q->n){for(int i=q->s;i<q->s+q->n;i++){Tr*T=tr+id[i];float*u=T->e1,*v=T->e2;float p[3]={d[1]*v[2]-d[2]*v[1],d[2]*v[0]-d[0]*v[2],d[0]*v[1]-d[1]*v[0]};float D=u[0]*p[0]+u[1]*p[1]+u[2]*p[2];if(fabsf(D)<1e-9)continue;D=1/D;float s[3]={o[0]-T->a[0],o[1]-T->a[1],o[2]-T->a[2]};float a=(s[0]*p[0]+s[1]*p[1]+s[2]*p[2])*D;if(a<0||a>1)continue;float c[3]={s[1]*u[2]-s[2]*u[1],s[2]*u[0]-s[0]*u[2],s[0]*u[1]-s[1]*u[0]};float b=(d[0]*c[0]+d[1]*c[1]+d[2]*c[2])*D;if(b<0||a+b>1)continue;float t=(v[0]*c[0]+v[1]*c[1]+v[2]*c[2])*D;if(t>1e-3&&t<tm)tm=t;}}else{st[sp++]=q->l;st[sp++]=q->r;}}return tm;}
static int W,H,mode,SP;static float*out;static int nxt=0;static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static void*wk(void*z){for(;;){pthread_mutex_lock(&mu);int y=nxt++;pthread_mutex_unlock(&mu);if(y>=H)return 0;unsigned s=y*7919+1;
 for(int x=0;x<W;x++){float sum=0;for(int i=0;i<SP;i++){
#define RN ((s=s*1664525u+1013904223u),(float)(s>>8)/16777216.f)
  float u=(x+RN)/W,v=(y+RN)/H,o[3],n[3],a[3],b[3];
  if(mode==0){o[0]=u*24.4f-12.2f;o[1]=.02f;o[2]=v*15.2f-7.6f;float t1[]={0,1,0},t2[]={1,0,0},t3[]={0,0,1};memcpy(n,t1,12);memcpy(a,t2,12);memcpy(b,t3,12);}
  else if(mode==1){o[0]=u*24.4f-12.2f;o[1]=2.75f*(1-v);o[2]=-7.585f;float t1[]={0,0,1},t2[]={1,0,0},t3[]={0,1,0};memcpy(n,t1,12);memcpy(a,t2,12);memcpy(b,t3,12);}
  else{o[0]=-12.085f;o[1]=2.75f*(1-v);o[2]=7.6f-u*15.2f;float t1[]={1,0,0},t2[]={0,0,1},t3[]={0,1,0};memcpy(n,t1,12);memcpy(a,t2,12);memcpy(b,t3,12);}
  float r1=(i+RN)/SP,r2=RN*6.2831853f,sr=sqrtf(r1),cz=sqrtf(1-r1),d[3];for(int j=0;j<3;j++)d[j]=a[j]*sr*cosf(r2)+b[j]*sr*sinf(r2)+n[j]*cz+1e-7f;
  float t=hit(o,d,2.2f);if(t>=2.2f)sum+=1;else sum+=.18f+.62f*powf(t/2.2f,.8f);}out[y*W+x]=sum/SP;}}}
int main(int c,char**v){FILE*f=fopen("tri.bin","rb");fseek(f,0,2);long L=ftell(f);rewind(f);V=malloc(L);fread(V,1,L,f);N=L/36;tr=malloc(N*sizeof(Tr));id=malloc(N*4);cen=malloc(N*12);nd=malloc(2*N*sizeof(Nd));for(int i=0;i<N;i++){id[i]=i;float*p=V+i*9;for(int j=0;j<3;j++){tr[i].a[j]=p[j];tr[i].e1[j]=p[3+j]-p[j];tr[i].e2[j]=p[6+j]-p[j];cen[i][j]=(p[j]+p[3+j]+p[6+j])/3;}}bld(0,N);
 int D[3][2]={{1152,720},{1536,176},{960,176}};char*nm[]={"floor","back","left"};SP=atoi(v[1]);for(mode=0;mode<(c>2?1:3);mode++){W=D[mode][0];H=D[mode][1];out=malloc(W*H*4);nxt=0;pthread_t t[2];for(int i=0;i<2;i++)pthread_create(t+i,0,wk,0);for(int i=0;i<2;i++)pthread_join(t[i],0);char q[64];sprintf(q,"%s.f32",nm[mode]);f=fopen(q,"wb");fwrite(out,4,W*H,f);fclose(f);}}
