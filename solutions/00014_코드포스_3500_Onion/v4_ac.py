# Codeforces 2206L — Onion / Storm and Rain v0.4
# 사용자 모티브: 점을 제거하기 전에 현재 껍질의 기울기와 양 끝점으로
#   안쪽 끝점을 미리 산출한다. 모듈러의 불변 격자, 감소형 점화식,
#   셰이더의 영역 소거, 테트리스의 확대 평행사변형 넓이를 연결한다.
# AI 구현: v0.3의 최초 사변형/국소 후보 압축을 한 번만 사용하고,
#   이후에는 현재 경계의 직선 구간에서 다음 정수 끝값을 직접 표현한다.
#   외부 영역의 존재/극값은 정수 몫의 합과 이분 탐색으로 판별한다.
#   몫 연산을 통한 반복 압축은 사용자가 전달한 Google AI 제안과도 연결된다.
# 미구현: 여러 회차를 한꺼번에 건너뛰는 점화식, 넓이 Delta만 추적하는 방식.
# Claude 풀이의 반평면 교차/유클리드식 꼭짓점 재귀 코드는 사용하지 않는다.
import sys


def ceildiv(a,b):
    return -((-a)//b)


def basis(n,a):
    # [기존 모티브: 토러스/평행사변형] v0.3의 가우스 기저 축소를 재사용.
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


def cross(p,q,r):
    return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])


def hull(points):
    # [기울기별 최대 양 끝점] AI 구현: 공선 중간점/비볼록 방향 소거.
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


def initial_hull(n,a,b,size=128):
    # [v0.3 재사용: 네 극점/사변형 외부 후보/셰이더 마스킹]
    # 최초에만 격자 열의 끝점을 블록별 국소 껍질로 압축한다.
    # 이후 껍질에는 이 열/블록을 저장하거나 순회하지 않는다.
    ux,uy,vx,vy=basis(n,a); h=n-1
    start=ceildiv(min(0,-uy*h)-ux*b,n)
    end=(max(0,-uy*h)+ux*(h-b))//n
    local=[]
    for s in range(start,end+1,size):
        lo,hi=[],[]
        for j in range(s,min(end+1,s+size)):
            x,y=j*vx,b+j*vy
            if ux: l,r=ceildiv(-x,ux),(h-x)//ux
            elif 0<=x<=h: l,r=-n*n,n*n
            else: continue
            if uy>0: l,r=max(l,ceildiv(-y,uy)),min(r,(h-y)//uy)
            elif uy<0: l,r=max(l,ceildiv(h-y,uy)),min(r,(-y)//uy)
            elif not 0<=y<=h: continue
            if l>r: continue
            p=(j,l)
            while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0: lo.pop()
            lo.append(p); p=(j,r)
            while len(hi)>=2 and cross(hi[-2],hi[-1],p)>=0: hi.pop()
            hi.append(p)
        local.extend(lo); local.extend(hi)
    if not local: return []
    xkey=lambda p:p[0]*vx+p[1]*ux
    ykey=lambda p:p[0]*vy+p[1]*uy
    base=hull([min(local,key=xkey),max(local,key=xkey),min(local,key=ykey),max(local,key=ykey)])
    if len(base)<3: return hull(local)
    edges=list(zip(base,base[1:]+base[:1]))
    c=set(base)
    for p in local:
        if any(cross(s,t,p)<0 for s,t in edges): c.add(p)
    return hull(c)


def floor_sum_range(l,r,p,c,d):
    # [변화점 묶기 / AI 구현] sum floor((p*x+c)/d).
    # 몫 부분은 산술합, 나머지는 축의 역할을 바꿔 계산한다.
    # 점/열을 개별 방문하지 않는다. 음수 기울기와 절편도 정규화한다.
    n=r-l+1; b=p*l+c
    q,p=divmod(p,d); z,b=divmod(b,d)
    ans=q*n*(n-1)//2+z*n
    while True:
        if p>=d:
            q,p=divmod(p,d); ans+=q*n*(n-1)//2
        if b>=d:
            q,b=divmod(b,d); ans+=q*n
        y=p*n+b
        if y<d: return ans
        n,b=divmod(y,d)
        p,d=d,p


def count_between(l,r,upper,lower):
    # [셰이더/영역 소거] 두 직선 사이에 정수 격자점이 몇 개 있는지
    # 생성 없이 계산한다. y의 실수 범위가 역전된 부분은 먼저 제외한다.
    if l>r: return 0
    p,c,d=upper; q,b,e=lower
    s=p*e-q*d; t=b*d-c*e
    if s>0: l=max(l,ceildiv(t,s))
    elif s<0: r=min(r,t//s)
    elif t>0: return 0
    if l>r: return 0
    return floor_sum_range(l,r,p,c,d)+floor_sum_range(l,r,-q,-b,e)+r-l+1


def value(x,line):
    p,c,d=line
    return (p*x+c)//d


def feasible(x,upper,lower):
    q,b,e=lower
    return value(x,upper)>=ceildiv(q*x+b,e)


def extreme_columns(l,r,upper,lower):
    # [사용자 모티브: 제거 전에 안쪽 양 끝점 계산]
    # 양 끝이 비었을 때만 구간의 점 존재 판정을 이분 탐색한다.
    left_ok=feasible(l,upper,lower); right_ok=feasible(r,upper,lower)
    if not left_ok and not right_ok and not count_between(l,r,upper,lower):
        return None
    if not left_ok:
        lo,hi=l,r
        while lo<hi:
            m=(lo+hi)//2
            if count_between(lo,m,upper,lower): hi=m
            else: lo=m+1
        l=lo
    if not right_ok:
        lo,hi=l,r
        while lo<hi:
            m=(lo+hi+1)//2
            if count_between(m,hi,upper,lower): lo=m
            else: hi=m-1
        r=lo
    return l,r


def cap_vertices(l,r,line):
    # [사용자 모티브: 관통선/바깥 영역/최대 끝점]
    # AI 구현: 유효한 두 끝점을 잇고, 그 선 위쪽에 있는 정수점을
    # 몫의 합으로 판정한다. 없으면 중간 열 전체를 건너뛴다.
    # 있으면 가장 멀리 떨어진 점을 찾아 두 구간으로 분할한다.
    # 이때 현재 끝점 사이의 현은 내부에 있으므로 현 위의 점은
    # 하단 경계를 따로 검사하지 않아도 된다(현재 조각은 두 직선 사이).
    p=(l,value(l,line)); q=(r,value(r,line))
    out=[p,q]; stack=[(p,q)]
    while stack:
        p,q=stack.pop()
        dx=q[0]-p[0]
        if dx<=1: continue
        dy=q[1]-p[1]; c=dx*p[1]-dy*p[0]
        a,b=p[0]+1,q[0]-1
        if not count_between(a,b,line,(dy,c+1,dx)): continue
        # 바깥쪽 외적의 최댓값: 원래 직선과 현의 차이는 1 미만이므로
        # 정수 외적은 dx 미만이다. 동률이면 가장 왼쪽 점을 선택한다.
        lo,hi=1,dx-1
        while lo<hi:
            m=(lo+hi+1)//2
            if count_between(a,b,line,(dy,c+m,dx)): lo=m
            else: hi=m-1
        cap=(dy,c+lo,dx)
        while a<b:
            m=(a+b)//2
            if count_between(a,m,line,cap): b=m
            else: a=m+1
        z=(a,value(a,line)); out.append(z)
        stack.append((p,z)); stack.append((z,q))
    return out


def next_hull(poly):
    # [사용자 모티브: 감소형 점화식/최소 단위/제거 전 다음 끝점]
    # 기존 껍질의 양 끝점으로 내부의 다음 정수 범위를 직접 결정한다.
    # 상단: y < U(j) → floor((p*j+c-1)/d)
    # 하단: y > L(j) → ceil((p*j+c+1)/d)
    # 실제 점 삭제, 블록 재구성, 전체 열 순회 없이 다음 껍질을 만든다.
    xmin=min(p[0] for p in poly)+1
    xmax=max(p[0] for p in poly)-1
    if xmin>xmax: return []
    upper=[]; lower=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        if p[0]==q[0]: continue
        # CCW의 오른쪽 진행 간선은 아래쪽, 왼쪽 진행은 위쪽이다.
        low=q[0]>p[0]
        if not low: p,q=q,p
        d=q[0]-p[0]; m=q[1]-p[1]; c=d*p[1]-m*p[0]
        l=max(xmin,p[0]); r=min(xmax,q[0])
        if l<=r:
            (lower if low else upper).append((l,r,(m,c+(1 if low else -1),d)))
    upper.sort(); lower.sort()
    # 서로 다른 기울기의 경계가 만나는 곳에서만 조각을 나눈다.
    # 조각 내부의 열은 직접 순회하지 않는다. 경계 열 중복은 무해하다.
    i=j=0; cand=[]
    while i<len(upper) and j<len(lower):
        a,b,u=upper[i]; c,d,v=lower[j]
        l,r=max(a,c),min(b,d)
        if l<=r:
            ext=extreme_columns(l,r,u,v)
            if ext is not None:
                l,r=ext
                cand.extend(cap_vertices(l,r,u))
                # 하단도 y의 부호만 반사하여 동일한 외부 판정을 사용한다.
                m,z,w=v
                cand.extend((x,-y) for x,y in cap_vertices(l,r,(-m,-z,w)))
        if b<=d: i+=1
        if d<=b: j+=1
    return hull(cand)


def twice_area(poly):
    # [테트리스/확대 평행사변형 절반] 기존 외적 합산을 유지한다.
    return sum(cross(poly[0],poly[i],poly[i+1]) for i in range(1,len(poly)-1))


def solve(n,a,b,k,stats=None):
    if a==0 or n<=2: return [0]*k
    if 2*a>n: a,b=n-a,n-1-b
    poly=initial_hull(n,a,b); ans=[]
    for i in range(k):
        if len(poly)<3: break
        ans.append(twice_area(poly)*n)
        if stats is not None: stats.append(len(poly))
        if i+1<k: poly=next_hull(poly)
    return ans+[0]*(k-len(ans))


if __name__=='__main__':
    n,a,b,k=map(int,sys.stdin.buffer.readline().split())
    print(*solve(n,a,b,k),sep='\n')
