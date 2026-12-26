// preview rasteriser and ambient occlusion for the model tools
// gcc -O3 -march=native -ffast-math -shared -fPIC -o native.so native.c -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { float x,y,z; } V3;
static inline V3 sub(V3 a,V3 b){return (V3){a.x-b.x,a.y-b.y,a.z-b.z};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}

typedef struct { float x,y,w,u,v; } Clip;

// what is closer than this is cut off, like in the game (0.05 blocks)
#define NEAR 0.8f

static int cut(const Clip*in,int n,Clip*out){
  int m=0;
  for(int i=0;i<n;i++){
    Clip a=in[i],b=in[(i+1)%n];
    if(a.w>=NEAR)out[m++]=a;
    if((a.w>=NEAR)!=(b.w>=NEAR)){
      float t=(NEAR-a.w)/(b.w-a.w);
      out[m++]=(Clip){a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,NEAR,a.u+(b.u-a.u)*t,a.v+(b.v-a.v)*t};
    }
  }
  return m;
}

// quads: n*4*3 positions (world), uv: n*4*2 (texels), normal n*3, flags n (1=emissive)
// mvp: row-major 4x4. img: w*h*3 float accum (linear 0..1), zbuf w*h
void raster(int n,const float*pos,const float*uv,const float*nrm,const int*flags,const float*tint,
            int tw,int th,const uint8_t*tex,const float*mvp,int w,int h,float*img,float*zbuf,
            float ambient,float diffuse,const float*fogc,float fogs,float foge){
  static const float L0[3]={0.16169f,0.80845f,-0.56592f},L1[3]={-0.16169f,0.80845f,0.56592f};
  for(int q=0;q<n;q++){
    Clip in[4],p[8];
    for(int k=0;k<4;k++){
      const float*o=pos+(q*4+k)*3;
      in[k]=(Clip){mvp[0]*o[0]+mvp[1]*o[1]+mvp[2]*o[2]+mvp[3],mvp[4]*o[0]+mvp[5]*o[1]+mvp[6]*o[2]+mvp[7],
                   mvp[12]*o[0]+mvp[13]*o[1]+mvp[14]*o[2]+mvp[15],uv[(q*4+k)*2],uv[(q*4+k)*2+1]};
    }
    int m=cut(in,4,p);
    if(m<3)continue;
    const float*N=nrm+q*3;
    float l0=N[0]*L0[0]+N[1]*L0[1]+N[2]*L0[2],l1=N[0]*L1[0]+N[1]*L1[1]+N[2]*L1[2];
    if(l0<0)l0=0; if(l1<0)l1=0;
    float lit=(l0+l1)*diffuse+ambient; if(lit>1)lit=1;
    int em=flags[q]&1; if(em)lit=1;
    for(int k=0;k<m;k++){ float i=1.f/p[k].w; p[k].x=(p[k].x*i*0.5f+0.5f)*w; p[k].y=(0.5f-p[k].y*i*0.5f)*h; p[k].w=i; p[k].u*=i; p[k].v*=i; }
    for(int t=1;t+1<m;t++){
      Clip a=p[0],b=p[t],c=p[t+1];
      float area=(b.x-a.x)*(c.y-a.y)-(c.x-a.x)*(b.y-a.y);
      if(fabsf(area)<1e-6f)continue;
      float ia=1.f/area;
      float fx0=fminf(a.x,fminf(b.x,c.x)),fx1=fmaxf(a.x,fmaxf(b.x,c.x)),fy0=fminf(a.y,fminf(b.y,c.y)),fy1=fmaxf(a.y,fmaxf(b.y,c.y));
      int x0=fx0<0?0:fx0>w?w:(int)fx0,x1=fx1<0?0:fx1>w?w:(int)ceilf(fx1);
      int y0=fy0<0?0:fy0>h?h:(int)fy0,y1=fy1<0?0:fy1>h?h:(int)ceilf(fy1);
      for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
        float px=x+0.5f,py=y+0.5f;
        float wb=((px-a.x)*(c.y-a.y)-(c.x-a.x)*(py-a.y))*ia;
        float wc=((b.x-a.x)*(py-a.y)-(px-a.x)*(b.y-a.y))*ia;
        float wa=1-wb-wc;
        if(wa<-1e-4f||wb<-1e-4f||wc<-1e-4f)continue;
        float depth=1.f/(wa*a.w+wb*b.w+wc*c.w);
        float*zb=zbuf+y*w+x;
        if(depth>=*zb-(em?0.01f:0))continue;
        int tu=(int)floorf((wa*a.u+wb*b.u+wc*c.u)*depth),tv=(int)floorf((wa*a.v+wb*b.v+wc*c.v)*depth);
        if(tu<0)tu=0; if(tv<0)tv=0; if(tu>=tw)tu=tw-1; if(tv>=th)tv=th-1;
        const uint8_t*tx=tex+(tv*tw+tu)*4;
        if(tx[3]<26)continue;
        *zb=depth;
        float f=(depth-fogs)/(foge-fogs); if(f<0)f=0; if(f>1)f=1; if(em)f*=0.55f;
        float*o=img+(y*w+x)*3;
        for(int k=0;k<3;k++){float cc=tx[k]/255.f*lit*(em?1.f:tint[k]); o[k]=cc*(1-f)+fogc[k]*f;}
      }
    }
  }
}

// boxes: nb * (center3, axes 3x3 (rows=unit axes), half3) = 15 floats
static inline float hitbox(const float*b,V3 o,V3 d,float maxd){
  V3 c={o.x-b[0],o.y-b[1],o.z-b[2]};
  float tmin=-1e9f,tmax=maxd;
  for(int k=0;k<3;k++){
    const float*ax=b+3+k*3; float h=b[12+k];
    float e=ax[0]*c.x+ax[1]*c.y+ax[2]*c.z, f=ax[0]*d.x+ax[1]*d.y+ax[2]*d.z;
    if(fabsf(f)>1e-7f){float i=1.f/f;float t1=(-h-e)*i,t2=(h-e)*i;if(t1>t2){float s=t1;t1=t2;t2=s;}
      if(t1>tmin)tmin=t1; if(t2<tmax)tmax=t2; if(tmin>tmax||tmax<0)return 1e9f;}
    else if(e<-h||e>h)return 1e9f;
  }
  return tmin>0?tmin:0;
}
// For every texel: point, normal, owner box. out: ao 0..1 (1=open), inside flag
void bake_ao(int nt,const float*p,const float*nn,const int*owner,int nb,const float*boxes,const float*brad,
             int nr,const float*dirs,float maxd,float*ao,uint8_t*inside){
  int*cand=(int*)malloc(sizeof(int)*nb);
  int last=-1,nc=0; float lcx=0,lcy=0,lcz=0;
  for(int i=0;i<nt;i++){
    V3 P={p[i*3],p[i*3+1],p[i*3+2]},N={nn[i*3],nn[i*3+1],nn[i*3+2]};
    if(owner[i]!=last||fabsf(P.x-lcx)+fabsf(P.y-lcy)+fabsf(P.z-lcz)>2.f){
      last=owner[i];lcx=P.x;lcy=P.y;lcz=P.z;nc=0;
      for(int b=0;b<nb;b++){const float*B=boxes+b*15;float dx=B[0]-P.x,dy=B[1]-P.y,dz=B[2]-P.z;
        float r=brad[b]+maxd+2.f; if(dx*dx+dy*dy+dz*dz<r*r)cand[nc++]=b;}
    }
    V3 O={P.x+N.x*0.04f,P.y+N.y*0.04f,P.z+N.z*0.04f};
    // tangent frame
    V3 up=fabsf(N.y)<0.9f?(V3){0,1,0}:(V3){1,0,0};
    V3 T={up.y*N.z-up.z*N.y,up.z*N.x-up.x*N.z,up.x*N.y-up.y*N.x};
    float tl=1.f/sqrtf(dot(T,T)); T.x*=tl;T.y*=tl;T.z*=tl;
    V3 B={N.y*T.z-N.z*T.y,N.z*T.x-N.x*T.z,N.x*T.y-N.y*T.x};
    int in=0;
    for(int c=0;c<nc&&!in;c++){ if(cand[c]==owner[i])continue; const float*bb=boxes+cand[c]*15;
      float ex=O.x-bb[0],ey=O.y-bb[1],ez=O.z-bb[2];int ok=1;
      for(int k=0;k<3;k++){const float*ax=bb+3+k*3;float e=ax[0]*ex+ax[1]*ey+ax[2]*ez;if(fabsf(e)>bb[12+k]-0.02f){ok=0;break;}}
      if(ok)in=1; }
    inside[i]=in;
    if(in){ao[i]=0;continue;}
    float occ=0;
    for(int r=0;r<nr;r++){
      const float*d=dirs+r*3;
      V3 D={T.x*d[0]+B.x*d[1]+N.x*d[2],T.y*d[0]+B.y*d[1]+N.y*d[2],T.z*d[0]+B.z*d[1]+N.z*d[2]};
      float best=maxd;
      for(int c=0;c<nc;c++){ if(cand[c]==owner[i])continue; float t=hitbox(boxes+cand[c]*15,O,D,best); if(t<best)best=t; if(best<=0.01f)break; }
      if(best<maxd){float k=1.f-best/maxd; occ+=k*(2.f-k);}   // near hits weigh more
    }
    ao[i]=1.f-occ/nr;
  }
  free(cand);
}

// ---- hair and cloth: chains of points, the same steps as in Strands.java

static inline float sq(const float*d){return d[0]*d[0]+d[1]*d[1]+d[2]*d[2];}

// pushes p out of a capsule (a, b, radius) and takes some of its sliding speed
static void capsule(float*p,float*q,const float*c,float r){
  float ab[3]={c[3]-c[0],c[4]-c[1],c[5]-c[2]},ap[3]={p[0]-c[0],p[1]-c[1],p[2]-c[2]};
  float l=sq(ab),t=l>1e-6f?(ap[0]*ab[0]+ap[1]*ab[1]+ap[2]*ab[2])/l:0;
  t=t<0?0:t>1?1:t;
  float d[3]={ap[0]-ab[0]*t,ap[1]-ab[1]*t,ap[2]-ab[2]*t};
  float m=sqrtf(sq(d)),R=fabsf(c[6])+r;
  if(m>=R||m<1e-5f)return;
  if(c[6]<0&&d[1]>0){
    // hair slides off a raised arm instead of being carried by it
    float h=sqrtf(d[0]*d[0]+d[2]*d[2]),k=sqrtf(R*R-d[1]*d[1])-h;
    if(h<1e-3f){ d[0]=ab[2]; d[2]=-ab[0]; h=sqrtf(d[0]*d[0]+d[2]*d[2])+1e-3f; }
    d[0]*=k/h; d[1]=0; d[2]*=k/h; m=1;
  }else{ float k=(R-m)/m; for(int i=0;i<3;i++)d[i]*=k; }
  for(int i=0;i<3;i++){ p[i]+=d[i]; q[i]+=d[i]+(p[i]-q[i]-d[i])*0.12f; }
}

// box: center, half size, cos and sin of its turn about y
static void block(float*p,float*q,const float*b,float r){
  float dx=p[0]-b[0],dy=p[1]-b[1],dz=p[2]-b[2];
  float x=dx*b[6]-dz*b[7],z=dx*b[7]+dz*b[6];
  float px=b[3]+r-fabsf(x),py=b[4]+r-fabsf(dy),pz=b[5]+r-fabsf(z);
  if(px<=0||py<=0||pz<=0)return;
  if(dy>0&&py<px+2&&py<pz+2)p[1]+=py;
  else if(px<pz){ float s=x<0?-px:px; p[0]+=s*b[6]; p[2]-=s*b[7]; }
  else { float s=z<0?-pz:pz; p[0]+=s*b[7]; p[2]+=s*b[6]; }
  for(int i=0;i<3;i++)q[i]+=(p[i]-q[i])*0.3f;
}

void strands(int sub,float dt,float g,float drag,float along,float speed,int ns,const int*first,const int*num,float*P,float*Q,const float*len,
             const float*rad,const float*bend,const float*fold,const float*root0,const float*root1,const float*dir0,const float*dir1,
             int nc,const float*c0,const float*c1,int nb,const float*box,float ground){
  float*c=(float*)malloc(sizeof(float)*7*(nc+1));
  float keep=expf(-dt/drag),fall=g*dt*dt,fast=speed*dt;
  for(int s=1;s<=sub;s++){
    float a=(float)s/sub;
    for(int i=0;i<nc*7;i++)c[i]=c0[i]+(c1[i]-c0[i])*a;
    for(int h=0;h<ns;h++){
      float*p=P+first[h]*3,*q=Q+first[h]*3;
      const float*l=len+first[h];
      int n=num[h];
      float r=rad[h];
      // most of the way the head goes, the hair goes along with it; only the rest makes it swing
      float go[3];
      for(int k=0;k<3;k++){ go[k]=(root1[h*3+k]-root0[h*3+k])/sub*along; p[k]=root0[h*3+k]+(root1[h*3+k]-root0[h*3+k])*a; q[k]=p[k]; }
      for(int i=1;i<=n;i++)for(int k=0;k<3;k++){ p[i*3+k]+=go[k]; q[i*3+k]+=go[k]; }
      float d[3]={dir0[h*3]+(dir1[h*3]-dir0[h*3])*a,dir0[h*3+1]+(dir1[h*3+1]-dir0[h*3+1])*a,dir0[h*3+2]+(dir1[h*3+2]-dir0[h*3+2])*a};
      for(int i=1;i<=n;i++){
        float*x=p+i*3,*o=q+i*3;
        float v[3]={(x[0]-o[0])*keep,(x[1]-o[1])*keep,(x[2]-o[2])*keep};
        float up=v[1]>0?v[1]:0,m=sqrtf(v[0]*v[0]+up*up+v[2]*v[2]),f=m>fast?fast/m:1;
        for(int k=0;k<3;k++){ o[k]=x[k]; x[k]+=v[k]*f; }
        // it may fly around a bit, but it does not stay up
        x[1]-=x[1]>p[1]+1?fall*3:fall;
        // hair does not like to bend: every piece wants to go on where the last one pointed
        for(int k=0;k<3;k++)x[k]+=(x[k-3]+d[k]*l[i-1]-x[k])*bend[h];
        for(int k=0;k<3;k++)d[k]=x[k]-x[k-3];
        m=sqrtf(sq(d)); if(m<1e-5f){d[0]=0;d[1]=-1;d[2]=0;m=1;}
        for(int k=0;k<3;k++)d[k]/=m;
      }
      for(int it=0;it<4;it++){
        for(int i=1;i<=n;i++){
          float*x=p+i*3; float e[3]={x[0]-x[-3],x[1]-x[-2],x[2]-x[-1]};
          float m=sqrtf(sq(e)); if(m<1e-5f)continue;
          float k0=(m-l[i-1])/m,w=i==1?1:0.5f;
          for(int k=0;k<3;k++){ x[k]-=e[k]*k0*w; if(i>1)x[k-3]+=e[k]*k0*0.5f; }
        }
        // no sharp corners
        for(int i=2;i<=n;i++){
          float*x=p+i*3; float a[3]={x[-3]-x[-6],x[-2]-x[-5],x[-1]-x[-4]},e[3]={x[0]-x[-3],x[1]-x[-2],x[2]-x[-1]};
          float la=sqrtf(sq(a)),le=sqrtf(sq(e)); if(la<1e-5f||le<1e-5f)continue;
          float co=(a[0]*e[0]+a[1]*e[1]+a[2]*e[2])/(la*le);
          if(co>=fold[h])continue;
          float w[3]; for(int k=0;k<3;k++)w[k]=e[k]/le-a[k]/la*co;
          float lw=sqrtf(sq(w)); if(lw<1e-4f)continue;
          float si=sqrtf(1-fold[h]*fold[h])/lw;
          for(int k=0;k<3;k++)x[k]=x[k-3]+(a[k]/la*fold[h]+w[k]*si)*le;
        }
        for(int i=1;i<=n;i++){
          float*x=p+i*3,*o=q+i*3;
          for(int k=0;k<nc;k++)capsule(x,o,c+k*7,r);
          for(int k=0;k<nb;k++)block(x,o,box+k*8,r);
          if(x[1]<ground+r)x[1]=ground+r;
        }
        // the middle of each piece must not cut through anything either
        for(int i=1;i<=n;i++){
          float*x=p+i*3,m[3],o[3],w=i==1?2:1;
          for(int k=0;k<3;k++)m[k]=o[k]=(x[k]+x[k-3])*0.5f;
          float was[3]={m[0],m[1],m[2]};
          for(int k=0;k<nc;k++)capsule(m,o,c+k*7,r);
          for(int k=0;k<nb;k++)block(m,o,box+k*8,r);
          for(int k=0;k<3;k++){ float v=m[k]-was[k]; x[k]+=v*w; q[i*3+k]+=v*w; if(i>1){ x[k-3]+=v; q[i*3+k-3]+=v; } }
        }
      }
      // the length has to be right whatever happened
      for(int i=1;i<=n;i++){
        float*x=p+i*3; float e[3]={x[0]-x[-3],x[1]-x[-2],x[2]-x[-1]};
        float m=sqrtf(sq(e)); if(m<1e-5f)continue;
        for(int k=0;k<3;k++)x[k]=x[k-3]+e[k]/m*l[i-1];
      }
    }
  }
  free(c);
}
