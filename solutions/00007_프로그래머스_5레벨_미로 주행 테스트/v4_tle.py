# 미로 주행 테스트 — V4 / 경계 기반 적응적 공간 분할
# 구현: AI 활용
# 사용자 착안: 세그먼트 트리 이외의 방식 및 격자점 집계의 경계 기반 공식 검토.
# AI 구체화: 경계가 만나는 노드만 분할하고 완전히 덮인 노드는 일괄 제거; 경계식·홀짝별 수열 합으로 차감 개수 계산.
# 시간 초과; 이전보다 느려졌다는 당시 관측.
# 원본의 실행 로직 및 docstring은 변경하지 않았다.

"""Experimental v4: adaptive boundary partition, WITHOUT a segment tree.

Each forbidden Manhattan diamond becomes an axis-aligned rectangle in
(u=x+y, v=x-y).  A spatial quadtree splits only nodes intersecting a
forbidden rectangle's boundary.  Fully covered nodes disappear at once.
Every removal is counted with a closed-form integer-lattice boundary sum.

Important: this is an experiment, not a worst-case O(K log K) solution.
It may time out or consume too much memory on hostile cases.
"""


# 지도 경계·홀짝 제약을 반영한 격자점 개수 계산.
def _count_rect(n, m, a, b, c, d):
    """Count integer (x,y) in board and a<=x+y<=b, c<=x-y<=d.

    The counting rule is boundary-based: row bounds are affine on a fixed
    number of pieces, and each piece sums a parity-specific progression.
    No grid points are individually enumerated.
    """
    a=max(a,0); b=min(b,n+m); c=max(c,-m); d=min(d,n)
    if a>b or c>d: return 0

    def bounds(u):
        return max(c,-u,u-2*m), min(d,u,2*n-u)
    cuts={a,b+1}
    for t in (m,n,-c,c+2*m,d,2*n-d):
        for k in (t,t+1):
            if a<k<=b: cuts.add(k)
    cuts=sorted(cuts)

    def row(u):
        low,high=bounds(u)
        low+=(u-low)&1
        return max(0,(high-low)//2+1)

    result=0
    for i in range(len(cuts)-1):
        left,right=cuts[i],cuts[i+1]-1
        low0,high0=bounds(left)
        low1,high1=bounds(right)
        ok0,ok1=low0<=high0,low1<=high1
        if ok0!=ok1:
            l,r=left,right
            if ok0:
                while l<r:
                    mid=(l+r+1)//2
                    if bounds(mid)[0]<=bounds(mid)[1]: l=mid
                    else: r=mid-1
                right=l
            else:
                while l<r:
                    mid=(l+r)//2
                    if bounds(mid)[0]<=bounds(mid)[1]: r=mid
                    else: l=mid+1
                left=l
        elif not ok0: continue
        for parity in (0,1):
            first=left+((left-parity)&1)
            if first>right: continue
            length=(right-first)//2+1
            r0=row(first)
            step=row(first+2)-r0 if length>1 else 0
            result+=length*r0+step*length*(length-1)//2
    return result


class _Node:
    __slots__=('a','b','c','d','remaining','children')
    def __init__(self,a,b,c,d,remaining):
        self.a=a;self.b=b;self.c=c;self.d=d
        self.remaining=remaining
        self.children=None


# 성공 조건의 교집합과 실패 조건의 제외 영역을 구성한다. 좌표변환 후에도 지도 경계 및 정수점의 홀짝 조건이 필요하다.
def solution(n,m,tests):
    ulo,uhi=0,n+m
    vlo,vhi=-m,n
    exclusions=[]
    for x,y,d,flag in tests:
        u=x+y;v=x-y
        if flag:
            ulo=max(ulo,u-d);uhi=min(uhi,u+d)
            vlo=max(vlo,v-d);vhi=min(vhi,v+d)
        else:
            exclusions.append((u-d,u+d,v-d,v+d))
    if ulo>uhi or vlo>vhi: return 0
    root=_Node(ulo,uhi,vlo,vhi,_count_rect(n,m,ulo,uhi,vlo,vhi))
    if not root.remaining: return 0

    # 완전 포함이면 즉시 차감하고 경계를 통과하는 경우에만 재귀 분할.
    def discard(node,a,b,c,d):
        # 이미 제외된 노드는 건너뛰고, 경계를 만나는 경우만 분할한다.
        if node.remaining==0 or a>node.b or b<node.a or c>node.d or d<node.c:
            return 0
        if a<=node.a and node.b<=b and c<=node.c and node.d<=d:
            removed=node.remaining
            node.remaining=0
            node.children=None
            return removed
        if node.a==node.b and node.c==node.d:
            return 0
        if node.children is None:
            # 긴 좌표 범위를 기준으로 분할하여 깊이 증가를 제한한다.
            if node.b-node.a>=node.d-node.c and node.a<node.b:
                mid=(node.a+node.b)//2
                boxes=((node.a,mid,node.c,node.d),(mid+1,node.b,node.c,node.d))
            else:
                mid=(node.c+node.d)//2
                boxes=((node.a,node.b,node.c,mid),(node.a,node.b,mid+1,node.d))
            node.children=[_Node(*box,_count_rect(n,m,*box)) for box in boxes]
        removed=0
        for child in node.children:
            if child.remaining:
                removed+=discard(child,a,b,c,d)
        node.remaining-=removed
        if node.remaining==0: node.children=None
        return removed

    # 큰 직사각형부터 처리하면 더 많은 노드를 건너뛸 수 있다.
    # 경험적 최적화일 뿐이며 최악 시간 복잡도를 개선한다고 보장하지 않는다.
    clipped=[]
    for a,b,c,d in exclusions:
        a=max(a,ulo);b=min(b,uhi);c=max(c,vlo);d=min(d,vhi)
        if a<=b and c<=d:
            clipped.append((a,b,c,d))
    clipped.sort(key=lambda box:(box[1]-box[0]+1)*(box[3]-box[2]+1),reverse=True)
    for a,b,c,d in clipped:
        discard(root,a,b,c,d)
        if root.remaining==0: return 0
    return root.remaining
