// Calcula la luz indirecta de la sala circular del museo y la guarda en assets/luz/museo.bin.
//   gcc -O3 -march=native -ffast-math -w -o /tmp/museo herramientas/luz/museo.c -lm -lpthread
//   /tmp/museo assets/luz/museo.bin
// La sala se repite cada 60 grados y cada tramo es simétrico, así que basta con calcular 30.
// Cada punto guarda tres luces por separado (claraboya, foseado del techo y obras) para poder atenuarlas en vivo.
// Las medidas viajan en la cabecera del archivo: sala.js construye la geometría con ellas. Se cambian solo aquí.
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <pthread.h>

#define PI 3.14159265358979f
static const float R=11.f,H=5.4f,HC=.5f,HS=1.5f,RO=4.2f,RC=10.5f; // muro, techo, foseado, claraboya
static const float W=6.f,AL=3.375f,Y0=.95f,ZP=11.32f;              // ventana de cada obra, 16:9
static const float BI=1.75f,BO=2.45f,BH=.43f,BB=.07f,BR=.14f;      // banca: radios, alto, separación del piso, retiro de la base
enum{MURO,PISO,TECHO,TIRO,BANCA,JAMBA,DINTEL,ALFEIZAR,CANTO,NS};
static const int NU[NS]={96,96,96,96,96,24,48,48,96},NV[NS]={128,160,72,20,60,64,20,20,10};
static const float ALB[NS]={.8f,.56f,.8f,.8f,.78f,.8f,.8f,.8f,.8f};
typedef struct{float c[3];}Lz;
static Lz*M[NS],*Mn[NS];static int SPP=24000,PASES=14;static float(*DIR)[3];

static Lz lee(int s,float u,float v){
  int nu=NU[s],nv=NV[s];float x=u*nu-.5f,y=v*nv-.5f;
  if(x<0)x=0;if(x>nu-1)x=nu-1;if(y<0)y=0;if(y>nv-1)y=nv-1;
  int i=(int)x,j=(int)y;if(i>nu-2)i=nu-2;if(j>nv-2)j=nv-2;float a=x-i,b=y-j;Lz o,*m=M[s];
  for(int k=0;k<3;k++)o.c[k]=ALB[s]*((m[j*nu+i].c[k]*(1-a)+m[j*nu+i+1].c[k]*a)*(1-b)+(m[(j+1)*nu+i].c[k]*(1-a)+m[(j+1)*nu+i+1].c[k]*a)*b);
  return o;}
static Lz emite(int k){Lz o={{0,0,0}};o.c[k]=1;return o;}
static float sector(float x,float z,float*c,float*s){ // ángulo dentro del tramo; c,s giran el tramo hasta el eje de la obra
  float a=atan2f(x,-z),k=roundf(a/(PI/3));*c=cosf(k*PI/3);*s=sinf(k*PI/3);return a-k*PI/3;}
static float zcil(float x){return sqrtf(R*R-x*x);}

// dentro del nicho, en ejes locales (x derecha, y arriba, z hacia afuera)
static float caja(const float*p,const float*d,int*cara){
  float t=1e9f,q;
  if(d[0]>1e-7f){q=(W/2-p[0])/d[0];if(q<t){t=q;*cara=0;}}else if(d[0]<-1e-7f){q=(-W/2-p[0])/d[0];if(q<t){t=q;*cara=0;}}
  if(d[1]>1e-7f){q=(Y0+AL-p[1])/d[1];if(q<t){t=q;*cara=1;}}else if(d[1]<-1e-7f){q=(Y0-p[1])/d[1];if(q<t){t=q;*cara=2;}}
  if(d[2]>1e-7f){q=(ZP-p[2])/d[2];if(q<t){t=q;*cara=3;}}
  return t<0?0:t;}
static Lz nicho(const float*p,int cara){
  if(cara==3){return emite(2);}
  if(cara==0){float z0=zcil(W/2);return lee(JAMBA,(p[2]-z0)/(ZP-z0),(p[1]-Y0)/AL);}
  float z0=zcil(p[0]);return lee(cara==1?DINTEL:ALFEIZAR,fabsf(p[0])/(W/2),(p[2]-z0)/(ZP-z0));}

static Lz rayo(const float*o,const float*d){ // desde dentro de la sala
  float a=d[0]*d[0]+d[2]*d[2]+1e-12f,b=o[0]*d[0]+o[2]*d[2],r2=o[0]*o[0]+o[2]*o[2],t=1e9f,q;int s=-1;
  #define RAD(T) ((o[0]+d[0]*(T))*(o[0]+d[0]*(T))+(o[2]+d[2]*(T))*(o[2]+d[2]*(T)))
  #define EN(T,E,F) (o[1]+d[1]*(T)>=(E)&&o[1]+d[1]*(T)<=(F))
  const float e=1e-4f;
  q=(-b+sqrtf(fmaxf(0,b*b-a*(r2-R*R))))/a;if(q>e){t=q;s=MURO;}
  if(d[1]<0){q=-o[1]/d[1];if(q>e&&q<t){t=q;s=PISO;}}
  if(d[1]>0){
    q=(H-o[1])/d[1];if(q>e&&q<t){float w=RAD(q);if(w>RO*RO&&w<RC*RC){t=q;s=TECHO;}}
    q=(H+HC-o[1])/d[1];if(q>e&&q<t){float w=RAD(q);if(w>=RC*RC){t=q;s=100;}}
    q=(H+HS-o[1])/d[1];if(q>e&&q<t&&RAD(q)<=RO*RO){t=q;s=101;}
    float D=b*b-a*(r2-RO*RO);if(D>0){q=(-b+sqrtf(D))/a;if(q>e&&q<t&&EN(q,H,H+HS)){t=q;s=TIRO;}}
  }
  {float D=b*b-a*(r2-RC*RC);if(D>0&&r2>RC*RC){q=(-b-sqrtf(D))/a;if(q>e&&q<t&&EN(q,H,H+HC)){t=q;s=CANTO;}}}
  if(o[1]<BH+.01f||d[1]<0){ // banca
    float D=b*b-a*(r2-BO*BO);if(D>0){q=(-b-sqrtf(D))/a;if(r2>BO*BO&&q>e&&q<t&&EN(q,BB,BH)){t=q;s=BANCA;}}
    D=b*b-a*(r2-BI*BI);if(D>0){q=(-b+sqrtf(D))/a;if(q>e&&q<t&&EN(q,BB,BH)){t=q;s=102;}}
    if(d[1]<0){q=(BH-o[1])/d[1];if(q>e&&q<t){float w=RAD(q);if(w>BI*BI&&w<BO*BO){t=q;s=103;}}}
    else if(d[1]>0){q=(BB-o[1])/d[1];if(q>e&&q<t){float w=RAD(q);if(w>BI*BI&&w<BO*BO){t=q;s=104;}}}
    float bo=BO-BR,bi=BI+BR;D=b*b-a*(r2-bo*bo);if(D>0&&r2>bo*bo){q=(-b-sqrtf(D))/a;if(q>e&&q<t&&EN(q,0,BB)){t=q;s=104;}}
    D=b*b-a*(r2-bi*bi);if(D>0&&r2<bi*bi){q=(-b+sqrtf(D))/a;if(q>e&&q<t&&EN(q,0,BB)){t=q;s=104;}}
  }
  if(s==100)return emite(1);if(s==101)return emite(0);if(s==104||s<0){Lz z={{0,0,0}};return z;}
  float p[3]={o[0]+d[0]*t,o[1]+d[1]*t,o[2]+d[2]*t},c,sn,f=sector(p[0],p[2],&c,&sn),u=fabsf(f)/(PI/6),r=sqrtf(p[0]*p[0]+p[2]*p[2]);
  switch(s){
    case PISO:return lee(PISO,u,r/R);
    case TECHO:return lee(TECHO,u,(r-RO)/(RC-RO));
    case TIRO:return lee(TIRO,u,(p[1]-H)/HS);
    case CANTO:return lee(CANTO,u,(p[1]-H)/HC);
    case BANCA:return lee(BANCA,u,(p[1]-BB)/(BH-BB)/3);
    case 103:return lee(BANCA,u,(1+(BO-r)/(BO-BI))/3);
    case 102:return lee(BANCA,u,(2+(BH-p[1])/(BH-BB))/3);}
  if(R*fabsf(sinf(f))<W/2&&p[1]>Y0&&p[1]<Y0+AL){
    float l[3]={p[0]*c+p[2]*sn,p[1],p[0]*sn-p[2]*c},m[3]={d[0]*c+d[2]*sn,d[1],d[0]*sn-d[2]*c};int k=3;float q2=caja(l,m,&k);
    for(int i=0;i<3;i++)l[i]+=m[i]*q2;return nicho(l,k);}
  return lee(MURO,u,p[1]/(H+HC));}
static Lz rayoNicho(const float*o,const float*d){ // desde una cara del nicho de la obra 0 (eje -z del mundo)
  int k=3;float t=caja(o,d,&k),a=d[0]*d[0]+d[2]*d[2]+1e-12f,b=o[0]*d[0]+o[2]*d[2],D=b*b-a*(o[0]*o[0]+o[2]*o[2]-R*R);
  if(D>0){float q=(-b-sqrtf(D))/a;if(q>=-1e-3f&&q<t){float p[3]={o[0]+d[0]*(q+2e-3f),o[1]+d[1]*(q+2e-3f),-(o[2]+d[2]*(q+2e-3f))},e[3]={d[0],d[1],-d[2]};
    if(p[0]*p[0]+p[2]*p[2]<R*R)return rayo(p,e);}}
  float p[3];for(int i=0;i<3;i++)p[i]=o[i]+d[i]*t;return nicho(p,k);}

static void punto(int s,float u,float v,float*p,float*n,int*en){ // posición y normal de cada texel
  float f=u*PI/6,x=sinf(f),z=-cosf(f),e=2e-3f,r;*en=0;
  switch(s){
    case MURO:r=R-e;p[0]=x*r;p[1]=v*(H+HC);p[2]=z*r;n[0]=-x;n[1]=0;n[2]=-z;break;
    case PISO:r=fmaxf(v*R,.02f);if(r>R-.01f)r=R-.01f;p[0]=x*r;p[1]=e;p[2]=z*r;n[0]=n[2]=0;n[1]=1;break;
    case TECHO:r=RO+v*(RC-RO);p[0]=x*r;p[1]=H-e;p[2]=z*r;n[0]=n[2]=0;n[1]=-1;break;
    case TIRO:r=RO-e;p[0]=x*r;p[1]=H+v*HS;p[2]=z*r;n[0]=-x;n[1]=0;n[2]=-z;break;
    case CANTO:r=RC+e;p[0]=x*r;p[1]=H+v*HC;p[2]=z*r;n[0]=x;n[1]=0;n[2]=z;break;
    case BANCA:v*=3;if(v<1){r=BO+e;p[1]=BB+v*(BH-BB);n[0]=x;n[1]=0;n[2]=z;}
      else if(v<2){r=BO-(v-1)*(BO-BI);p[1]=BH+e;n[0]=n[2]=0;n[1]=1;}
      else{r=BI-e;p[1]=BH-(v-2)*(BH-BB);n[0]=-x;n[1]=0;n[2]=-z;}p[0]=x*r;p[2]=z*r;break;
    case JAMBA:{float z0=zcil(W/2);*en=1;p[0]=W/2-e;p[1]=Y0+v*AL;p[2]=z0+u*(ZP-z0);n[0]=-1;n[1]=n[2]=0;break;}
    default:{*en=1;p[0]=u*W/2;float z0=zcil(p[0]);p[1]=s==DINTEL?Y0+AL-e:Y0+e;p[2]=z0+v*(ZP-z0);n[0]=n[2]=0;n[1]=s==DINTEL?-1:1;}}}

static int sig;static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static void*obrero(void*z){(void)z;for(;;){
  pthread_mutex_lock(&mu);int k=sig++;pthread_mutex_unlock(&mu);int s=0;while(s<NS&&k>=NV[s])k-=NV[s++];if(s==NS)return 0;
  for(int i=0;i<NU[s];i++){float p[3],n[3],a[3],b[3];int en;punto(s,(i+.5f)/NU[s],(k+.5f)/NV[s],p,n,&en);
    if(fabsf(n[1])>.5f){a[0]=1;a[1]=a[2]=0;}else{a[0]=a[2]=0;a[1]=1;}
    b[0]=n[1]*a[2]-n[2]*a[1];b[1]=n[2]*a[0]-n[0]*a[2];b[2]=n[0]*a[1]-n[1]*a[0];
    double S[3]={0,0,0};for(int q=0;q<SPP;q++){float d[3];for(int j=0;j<3;j++)d[j]=a[j]*DIR[q][0]+b[j]*DIR[q][1]+n[j]*DIR[q][2]+1e-7f;
      Lz l=en?rayoNicho(p,d):rayo(p,d);for(int j=0;j<3;j++)S[j]+=l.c[j];}
    for(int j=0;j<3;j++)Mn[s][k*NU[s]+i].c[j]=S[j]/SPP;}}}

static uint16_t medio(float f){uint32_t x;memcpy(&x,&f,4);int e=(int)((x>>23)&255)-112;uint32_t m=x&0x7fffff;
  if(e<=0)return 0;if(e>=31)return 0x7bff;uint32_t h=(e<<10)|(m>>13);if(m&0x1000)h++;return h;}
int main(int c,char**v){
  if(c<2){fprintf(stderr,"uso: museo salida.bin [muestras]\n");return 1;}if(c>2)SPP=atoi(v[2]);
  DIR=malloc(SPP*12);for(int i=0;i<SPP;i++){double u=fmod(.5+i*.7548776662466927,1),w=fmod(.5+i*.5698402909980532,1);float r=sqrtf(u);
    DIR[i][0]=r*cosf(2*PI*w);DIR[i][1]=r*sinf(2*PI*w);DIR[i][2]=sqrtf(1-u);}
  for(int s=0;s<NS;s++){M[s]=calloc(NU[s]*NV[s],sizeof(Lz));Mn[s]=calloc(NU[s]*NV[s],sizeof(Lz));}
  for(int k=0;k<PASES;k++){sig=0;pthread_t t[16];int nt=8;for(int i=0;i<nt;i++)pthread_create(t+i,0,obrero,0);for(int i=0;i<nt;i++)pthread_join(t[i],0);
    for(int s=0;s<NS;s++){Lz*x=M[s];M[s]=Mn[s];Mn[s]=x;}
    Lz a=M[MURO][NU[0]*40+90],b=M[PISO][NU[1]*60+10];printf("pase %d  muro %.4f %.4f %.4f  piso %.4f %.4f %.4f\n",k+1,a.c[0],a.c[1],a.c[2],b.c[0],b.c[1],b.c[2]);fflush(stdout);}
  float h[64]={1,R,H,HC,HS,RO,RC,W,AL,Y0,ZP,BI,BO,BH,BB,BR,NS};for(int s=0;s<NS;s++){h[17+2*s]=NU[s];h[18+2*s]=NV[s];}
  FILE*f=fopen(v[1],"wb");if(!f){perror(v[1]);return 1;}fwrite(h,4,64,f);
  for(int s=0;s<NS;s++)for(int i=0;i<NU[s]*NV[s];i++){uint16_t q[4]={medio(M[s][i].c[0]),medio(M[s][i].c[1]),medio(M[s][i].c[2]),0x3c00};fwrite(q,2,4,f);}
  printf("bytes %ld\n",ftell(f));fclose(f);return 0;}
