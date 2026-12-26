# Codeforces 2206L — Onion / Storm and Rain v0.3
# 사용자 모티브: x/y 극점으로 사변형 구성 → 외부 영역의 후보 집합 →
#   기울기별 최대 양 끝점 → 확대 평행사변형의 절반 넓이 누적.
#   셰이더의 마스킹, 테트리스, 집합 연산, 상태 상속, 변화점 묶기.
# AI 구현: 기존 v1의 격자 기저/빗줄기 구간을 재사용하고, 구간 블록의
#   국소 볼록 경계를 캐시한다. 외부 집합은 블록 극점으로 압축한다.
#   외적 체인 및 gcd를 이용한 경계 갱신은 AI의 구체적인 구현 선택이다.
# 미구현: 여러 껍질을 한꺼번에 예측하는 점화식, 완전한 무순회 극점 역산.
# Claude/에디토리얼 코드를 가져오지 않고 기존 v1에서 확장한 시제품이다.
import sys
from math import gcd


def basis(n,a):
    # [기존 모티브: 토러스, 평행사변형 격자] v1의 정수 가우스 기저 축소.
    ux,uy,vx,vy=1,a,0,n
    while True:
        uu,vv=ux*ux+uy*uy,vx*vx+vy*vy
        if vv<uu:
            ux,uy,vx,vy=vx,vy,ux,uy
            uu,vv=vv,uu
        d=ux*vx+uy*vy
        if 2*abs(d)<=uu: break
        q=(2*d+uu)//(2*uu)
        vx-=q*ux; vy-=q*uy
    if ux<0 or (ux==0 and uy<0): ux,uy=-ux,-uy
    if ux*vy-uy*vx<0: vx,vy=-vx,-vy
    return ux,uy,vx,vy


def ceildiv(a,b): return -((-a)//b)


def cross(p,q,r):
    return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])


def hull(points):
    # [모티브: 기울기별 최대 양 끝점] AI 구현: 외적을 이용해 볼록성을
    # 만족하지 않는 방향과 동일 직선의 중간점을 제거한다. 점쌍 전수 비교 없음.
    pts=sorted(set(points))
    if len(pts)<=1: return pts
    lo,hi=[],[]
    for p in pts:
        while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0: hi.pop()
        hi.append(p)
    return lo[:-1]+hi[:-1]


class Block:
    __slots__=('start','lo','hi','dl','dh','low','high','ext','width','dirty')
    def __init__(self,start,lo,hi):
        self.start,self.lo,self.hi=start,lo,hi
        self.dl=self.dh=0
        self.low,self.high,self.ext=[],[],()
        self.width=-1; self.dirty=True

    def rebuild(self):
        # [AI 구현: 집합 압축] 빗줄기 양 끝점의 국소 볼록 경계를 캐시한다.
        # 국소 볼록 경계의 내부점은 전체 볼록 껍질의 꼭짓점이 될 수 없다.
        # 공선 중간점은 면적 계산에서만 제외하고, 실제 제거는 별도로 수행한다.
        lch,hch=[],[]
        start,dl,dh=self.start,self.dl,self.dh
        width=None
        for i,l in enumerate(self.lo):
            if l is None: continue
            r=self.hi[i]
            if l+dl>r+dh:
                self.lo[i]=None; continue
            w=r+dh-l-dl
            width=w if width is None or w<width else width
            j=start+i; p=(j,l)
            while len(lch)>=2 and cross(lch[-2],lch[-1],p)<=0: lch.pop()
            lch.append(p); p=(j,r)
            while len(hch)>=2 and cross(hch[-2],hch[-1],p)>=0: hch.pop()
            hch.append(p)
        self.low,self.high=lch,hch
        self.width=-1 if width is None else width
        self.dirty=False

    def refresh(self,ux,uy,vx,vy):
        if self.dirty: self.rebuild()
        if not self.low:
            self.ext=(); return
        # [사용자 모티브: 원래 x/y 범위에서 극점 선정] 격자 좌표(j,i)의
        # 원래 x,y는 선형함수이므로 국소 꼭짓점만으로 극값을 얻는다.
        pts=[(j,i+self.dl) for j,i in self.low]+[(j,i+self.dh) for j,i in self.high]
        self.ext=(min(pts,key=lambda p:p[0]*vx+p[1]*ux),max(pts,key=lambda p:p[0]*vx+p[1]*ux),
                  min(pts,key=lambda p:p[0]*vy+p[1]*uy),max(pts,key=lambda p:p[0]*vy+p[1]*uy))

    def shift(self,lower,left,right,step):
        # [모티브: 변화점 묶기/도트 대미지 상태 상속] 전체 블록의 한쪽 끝값이
        # 동일하게 이동하면 오프셋만 갱신. 행이 사라질 수 있으면 재계산한다.
        if step==1 and left==0 and right==len(self.lo)-1 and not self.dirty and self.width>=1:
            if lower: self.dl+=1
            else: self.dh-=1
            self.width-=1; return
        arr=self.lo if lower else self.hi
        delta=1 if lower else -1
        for i in range(left,right+1,step):
            if self.lo[i] is not None: arr[i]+=delta
        self.dirty=True

    def erase(self,i):
        self.lo[i]=None; self.dirty=True


def make_blocks(n,a,b,size):
    # [기존 모티브: 빗줄기와 모니터] n개 점 대신 j별 정수 i 구간만 생성.
    ux,uy,vx,vy=basis(n,a); h=n-1
    start=ceildiv(min(0,-uy*h)-ux*b,n)
    end=(max(0,-uy*h)+ux*(h-b))//n
    blocks=[]
    for s in range(start,end+1,size):
        low,high=[],[]
        for j in range(s,min(end+1,s+size)):
            x,y=j*vx,b+j*vy
            if ux: l,r=ceildiv(-x,ux),(h-x)//ux
            elif 0<=x<=h: l,r=-n*n,n*n
            else: low.append(None); high.append(0); continue
            if uy>0: l,r=max(l,ceildiv(-y,uy)),min(r,(h-y)//uy)
            elif uy<0: l,r=max(l,ceildiv(h-y,uy)),min(r,(-y)//uy)
            elif not 0<=y<=h: low.append(None); high.append(0); continue
            low.append(l if l<=r else None); high.append(r)
        blocks.append(Block(s,low,high))
    return start,blocks,(ux,uy,vx,vy)


def outer_candidates(blocks,vec):
    ux,uy,vx,vy=vec; ex=[]
    for block in blocks:
        block.refresh(ux,uy,vx,vy); ex.extend(block.ext)
    if not ex: return [],0
    # [사용자 모티브: 네 극점 → 초기 사변형] 원래 좌표계의 극점을 선택한다.
    base=hull([min(ex,key=lambda p:p[0]*vx+p[1]*ux),max(ex,key=lambda p:p[0]*vx+p[1]*ux),
               min(ex,key=lambda p:p[0]*vy+p[1]*uy),max(ex,key=lambda p:p[0]*vy+p[1]*uy)])
    candidates=set(base)
    # [사용자 모티브: 외부 후보 집합/셰이더 마스킹] 초기 사변형의 바깥만
    # 후보에 넣는다. 모든 외부 점을 열거하지 않고 국소 꼭짓점으로 압축하는
    # 것은 AI 구현 선택이다. 초기 사변형이 퇴화하면 마스크를 생략한다.
    if len(base)>=3:
        edges=[(q[0]-p[0],q[1]-p[1],(q[0]-p[0])*p[1]-(q[1]-p[1])*p[0]) for p,q in zip(base,base[1:]+base[:1])]
        for block in blocks:
            for chain,delta in ((block.low,block.dl),(block.high,block.dh)):
                for j,i in chain:
                    i+=delta
                    for dx,dy,c in edges:
                        if dx*i-dy*j<c:
                            candidates.add((j,i)); break
    else:
        for block in blocks:
            candidates.update((j,i+block.dl) for j,i in block.low)
            candidates.update((j,i+block.dh) for j,i in block.high)
    return hull(candidates),len(candidates)


def twice_area(poly):
    # [사용자 모티브: 확대 평행사변형의 절반, 테트리스] AI 구현: 삼각형
    # 외적 합산으로 두 배 넓이를 구한다. 격자 셀 자체의 재결합은 미구현.
    return sum(cross(poly[0],poly[i],poly[i+1]) for i in range(1,len(poly)-1))


def remove_boundary(poly,blocks,start,size):
    # [모티브: 기울기/최소 격자 단위/배수] 확정된 양 끝점의 gcd로 간선의
    # 최소 격자 벡터를 얻는다. 전체 행을 훑지 않고 경계에 닿는 행만 갱신.
    # 같은 체인의 이웃 간선은 꼭짓점을 중복 제거하지 않게 반열린 구간으로 처리.
    left=min(p[0] for p in poly); right=max(p[0] for p in poly)
    for p,q in zip(poly,poly[1:]+poly[:1]):
        dj,di=q[0]-p[0],q[1]-p[1]
        if not dj: continue
        lower=dj>0; step=abs(dj)//gcd(abs(dj),abs(di))
        if lower: l,r=p[0],q[0]-step
        else: l,r=q[0]+step,p[0]
        l+=max(0,ceildiv(left+1-l,step))*step
        r-=max(0,ceildiv(r-(right-1),step))*step
        while l<=r:
            block=blocks[(l-start)//size]
            e=min(r,block.start+len(block.lo)-1)
            e=l+(e-l)//step*step
            block.shift(lower,l-block.start,e-block.start,step)
            l=e+step
    # 좌우 극단 행 전체는 경계에 해당한다. 나머지는 다음 회차에 상속한다.
    for j in (left,right):
        block=blocks[(j-start)//size]; block.erase(j-block.start)


def solve(n,a,b,k,stats=None,size=128):
    if a==0 or n<=2: return [0]*k
    # [기존 모티브: 반사대칭] y -> n-1-y는 껍질과 넓이를 보존한다.
    if 2*a>n: a,b=n-a,n-1-b
    start,blocks,vec=make_blocks(n,a,b,size); ans=[]
    for _ in range(k):
        poly,nc=outer_candidates(blocks,vec)
        if len(poly)<3: break
        ans.append(twice_area(poly)*n)
        if stats is not None: stats.append((nc,len(poly)))
        remove_boundary(poly,blocks,start,size)
    return ans+[0]*(k-len(ans))


if __name__=='__main__':
    n,a,b,k=map(int,sys.stdin.buffer.readline().split())
    print(*solve(n,a,b,k),sep='\n')
