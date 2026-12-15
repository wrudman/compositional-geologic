from distance_comparison_constraints import MIN_REFERENCE_DISTANCE_RATIO
import Graph
from line_crossing_quality import assess_line_polygon, assess_crossed_regions, DEFAULT_MIN_SMALLER_AREA_FRACTION
import Split
import FinalizeFaces
import numpy as np
from itertools import product
import random
import matplotlib.pyplot as plt


global epsilon, angleeps,smallDist, extremeVertexGap, smallAng, failureOutput
epsilon = 0.0001
angleeps = 0.00001
smallDist = 0.07
extremeVertexGap = 0.05
smallAng=0.15
failureOutput = ("", "", False, 0)


#Definiton for convexity, passing thorough interior etc
# convex_def = (
#     "A region is convex if, for any two points inside the region, the straight line between them stays entirely inside the region (e.g., a square or a circle).\n"
#     "A region is not convex if it has a "dent" or "cave-in." In this case, you can pick two points inside the region such that the straight line between them is not entirely contained within the region.\n"
# )
# union_def = (
#     "A region union is the region formed by two or more adjacent regions. The union is treated as a single region. The shared boundary between the original regions is ignored and is not part of the outer boundary of the resulting region.\n"
# )
# int_angle_def = (
#     "An interior angle is the angle inside a region at a corner (vertex), formed by the two edges meeting at that vertex.\n"
# )

union_def  = ""
int_angle_def = ""
border_edge_def = (
    "Bordering along an edge is not the same as bordering along a vertex.\n"
)
pass_interior_def = (
    "Do not include a region if the line only coincides with its boundary without entering its interior.\n" 
)
multiple_times_def = (
    "If the line enters and exits a region more than once, list it multiple times.\n"
)
outside_def = (
    "Treat the area outside the frame as a region labeled “Outside”.\n"
)
none_answer_def = (
    "Enter \"None\" if there are none.\n"
)


def BuildReferenceProgram(question_id, *generation_inputs):
    """Build the instance reference before rendering question text."""
    from reference_programs import build_reference_program_from_inputs
    return build_reference_program_from_inputs(
        question_id, *generation_inputs
    )



class PseudoFace:
    def __init__(self,vertices,edges):
        self.vertices = vertices
        self.edges = edges
        self.bounded = True
        self.convex = Graph.computeConvex(self)
        self.box = Graph.BoundingBox(self)
        self.trueVertices  = FinalizeFaces.SetTrueVertices(self)  
        self.numSides = len(self.trueVertices)-1
        self.letter = 'Z'


#                          QUESTION 1 

def FaceLocalComplexity(face):
    """Raw local structure score used to target complex, still-valid regions."""
    if not getattr(face, "bounded", False):
        return float("-inf")
    neighbors = {
        edge.reverse.leftFace
        for edge in face.edges
        if edge.reverse.leftFace and edge.reverse.leftFace.bounded
    }
    true_vertex_count = max(0, len(getattr(face, "trueVertices", [])) - 1)
    nonconvex_bonus = 2 if not getattr(face, "convex", True) else 0
    interior_bonus = 1 if all(
        edge.reverse.leftFace and edge.reverse.leftFace.bounded
        for edge in face.edges
    ) else 0
    return true_vertex_count + len(neighbors) + nonconvex_bonus + interior_bonus


def VertexLocalComplexity(vertex):
    """Score a vertex by junction degree and surrounding region complexity."""
    bounded_faces = {
        face for face in getattr(vertex, "faces", [])
        if face and face.bounded
    }
    incident_complexity = sum(
        max(0, len(getattr(face, "trueVertices", [])) - 1)
        for face in bounded_faces
    )
    frame_bonus = 0 if any(not face.bounded for face in getattr(vertex, "faces", [])) else 2
    return (3 * len(bounded_faces)) + (0.25 * incident_complexity) + frame_bonus


def AdjacentPairLocalComplexity(fa, fb):
    """Score an adjacent region pair by union boundary and external neighbors."""
    if fa == fb or not fa.bounded or not fb.bounded:
        return float("-inf")
    shared = any(edge.reverse.leftFace == fb for edge in fa.edges)
    if not shared:
        return float("-inf")
    external_neighbors = set()
    for face, other in ((fa, fb), (fb, fa)):
        for edge in face.edges:
            neighbor = edge.reverse.leftFace
            if neighbor and neighbor.bounded and neighbor != other:
                external_neighbors.add(neighbor)
    return (
        FaceLocalComplexity(fa)
        + FaceLocalComplexity(fb)
        + len(external_neighbors)
    )

def DisplayQAs(qaList):
    for qa in qaList:
        question,answerText = qa
        print(question)
        print(answerText)
         

def Question1(face):
    question = "Which regions share an edge with region " + face.letter + "?\n\n"
    question += "A region that touches region " + face.letter + " only at a vertex does not count.\n"
    question += none_answer_def
    answerSet = set()
    for e in face.edges:
        fb = e.reverse.leftFace        
        if fb.bounded:
            answerSet.add(fb)
    answerText = Faces2Text(answerSet)         
    return question, answerText, answerSet, len(answerSet)

#                          QUESTION 2

def Question2(fa, fb):
    """Comparative reasoning: Do two regions have the same number of edges?"""
    if fa == fb or not fa.bounded or not fb.bounded:
        return failureOutput
    
    # Reuse your existing numSides attribute
    count_a = fa.numSides
    count_b = fb.numSides
    
    question = f"Do region {fa.letter} and region {fb.letter} have the same number of edges?\n"
    answerText = "Yes" if count_a == count_b else "No"
    
    # Quality: More sides = harder counting task
    quality = (count_a + count_b) / 4.0
    return question, answerText, (count_a == count_b), quality                                               



def DirsOnLeftSide(d,da,db):
    global angleeps
    if da < d:
        da = da+2*np.pi
    if db < d:
        db = db+2*np.pi   
    return d-angleeps < da and da < db and db < d+np.pi+angleeps



def Q2FacesFromVertices(vvs,quad):
    global verticesIn,angleeps
    verticesIn = set()
    quadDirs=[]
    for i in range(4):
        quadDirs += [Graph.PointDirection(quad[i],quad[i+1])]
    for v in vvs:
        if inQuad(v.p,quad): 
            verticesIn.add(v)
            for f in v.faces:
                AddFacesIn(f)
        else: 
            for i in range(4):
                if PointOnQuadBoundary(v.p,quad[i],quad[i+1]):
                    for e in v.outarcs:
                        if BetweenDirs(quadDirs[i],e.direction,quadDirs[i]+np.pi):
                           AddFacesIn(e.leftFace)
                           AddFacesIn(e.reverse.leftFace)


def inQuad(p,quad):
    for i in range(4):
        if quad[i+1] != quad[i] and not leftOf(p,quad[i],quad[i+1]):
            return False
    return True


def leftOf(p,qa,qb):
    return (p.y-qa.y)*(qb.x-qa.x) - (p.x-qa.x)*(qb.y-qa.y) > epsilon

# returns True if p lies on the line strictly between pa and pb (with an epsilon separation)  
def PointOnQuadBoundary(p,qa,qb):
    global epsilon
    return ((abs((p.y-qa.y)*(qb.x-qa.x) - (p.x-qa.x)*(qb.y-qa.y)) < epsilon) and 
               ((p.x-qa.x)*(qb.x-p.x) + (p.y-qa.y)*(qb.y-p.y) > epsilon))

def Q2FacesFromEdges(edges,quad):
    for e in edges:
        if EdgeCrossesThroughQuad(e,quad): 
            AddFacesIn(e.leftFace)
            AddFacesIn(e.reverse.leftFace)
        if EdgeAlignsBoundary(e,quad):
            AddFacesIn(e.leftFace)

def EdgeAlignsBoundary(e,quad):
    for i in range(4):
        if DirectedSegmentsAlign(e.tail.p,e.head.p,quad[i],quad[i+1]):
           return True
    return False

# pa,pb,qa,qb are collinear; pa-pb is parallel to qa-qb (rather than anti-parallel)
# and overlaps it.

def DirectedSegmentsAlign(pa,pb,qa,qb):
    return (Graph.parallel(pa,pb,qa,qb) and Graph.parallel(qa,pa,qa,qb) and
            ((pb.x-pa.x)*(qb.x-qa.x) + (pb.y-pa.y)*(qb.y-qa.y) > epsilon) and
            ((pb.x-qa.x)*(pb.x-pa.x) + (pb.y-qa.y)*(pb.y-pa.y) > epsilon) and
            ((qb.x-pa.x)*(pb.x-pa.x) + (qb.y-pa.y)*(pb.y-pa.y) > epsilon))

def AddFacesIn(face):
    global facesIn, facesOut
    if face.bounded and face not in facesOut:
       facesIn.add(face)

def EdgeCrossesThroughQuad(e,quad):
    global verticesIn
    if e.tail in verticesIn or e.head in verticesIn:
        return False
    if (quad[0]==quad[1]) or (quad[2]==quad[3]):
        return False
    pt = e.tail.p
    ph = e.head.p
    if (Graph.parallel(pt,ph,quad[0],quad[1]) or
        Graph.parallel(pt,ph,quad[2],quad[3])):
        return False
    crossBot =  Graph.lineIntersect(pt,ph,quad[0],quad[1])
    crossTop =  Graph.lineIntersect(pt,ph,quad[2],quad[3])
    midpoint = Graph.midpoint(crossBot,crossTop)
    return (Graph.lineBetween(crossBot,quad[0],quad[1]) and 
              Graph.lineBetween(crossBot,pt,ph) and
              Graph.lineBetween(crossTop,quad[2],quad[3]) and
              Graph.lineBetween(crossTop,pt,ph) and
              inQuad(midpoint,quad))
  
      
def VerticesBetweenOnFace(face,va,vb):
    i = face.vertices.index(va)
    j = face.vertices.index(vb)
    if i < j:
        return face.vertices[i+1:j]
    else:
        return face.vertices[i+1:] + face.vertices[1:j]
           
  
def BetweenDirs(da,db,dc):
    global angleeps
    ba = db - da
    cb = dc - db
    if ba < 0:
        ba = ba+2*np.pi
    if cb < 0:
        cb = ba+2*np.pi
    return ba < np.pi-angleeps and cb < np.pi-angleeps  

# #                          QUESTION 3            

# def Question3(map):
#     question = "Which if any of the regions are not convex?\n" + convex_def 
#     answerSet = set()
#     for face in map.faces:            
#         if face.bounded and not face.convex:
#             answerSet.add(face)
#     answerText = Faces2Text(answerSet)         
#     return question, answerText, answerSet, 1+len(answerSet)
    


#                          QUESTION 4

def Question4(face,v,cyclicDirection,vIdentCode):
    if v not in face.vertices:
        return failureOutput
    vName = identifyVertexForQ11(v,face,vIdentCode)
    if vName == "":
         return failureOutput  
    questionText = "Let v₁ be " + vName + ". "
    questionText += "Starting at v₁, trace the boundary of region " + face.letter + " "
    questionText += cyclicPhrase(cyclicDirection) + " until you return to v₁. "
    questionText += "List, in order, the regions on the other side of " + face.letter + "’s boundary.\n\n"
    questionText += outside_def
    questionText += (
        "If you leave a region and encounter it again later, list it again.\n"
    )
    questionText += "Contact at a single vertex does not count.\n"
    answerList = Question4Compute(face,v,cyclicDirection)
    if (answerList == []):
        return failureOutput
    answerText = Faces2Text(answerList) 
    return questionText, answerText, answerList, len(answerList)

# Exclude questions where the path passes some face on a single vertex, because
# of ambiguity

def Question4Compute(face,v,CyclicDirection):
    faceList = []
    found = False
    Done = False
    for e in face.edges:       
        if len(e.tail.outarcs) > 3: # Avoid the ambiguity involved when two faces meet at a single vertex
            return []
        if e.tail == v:
            found = True
        if found:
            newFace = e.reverse.leftFace
            if faceList == []:
                faceList = [newFace]
            elif faceList[-1] != newFace:
                faceList += [newFace]   
    if face.edges[-1].head != v:
        for e in face.edges:
            newFace = e.reverse.leftFace
            if faceList[-1] != newFace:
                faceList += [newFace]
            if e.head == v:
                break
    if not CyclicDirection:  
        faceList.reverse()
    # The traversal starts at a vertex, so one continuous neighboring region
    # can otherwise appear at both the beginning and end of the cyclic list.
    if len(faceList) > 1 and faceList[0] == faceList[-1]:
        faceList.pop()
    return faceList
    
        
def cyclicPhrase(direction):
    if direction:
        return "counterclockwise"
    else:
        return "clockwise"

def oppSidePhrase(direction):
     if direction:
         return "right"
     else:
         return "left"

#                          QUESTION 5

def Question5(map):
    question = "Which pairs of regions share at least one vertex but do not share an edge?\n\n"
    question += ("List a pair only once, even if the two regions share more than one vertex.\n\n")
    question += none_answer_def
    answerSet = set()
    for v in map.vertices:  
        ff = v.faces
        for i in range(len(ff)-1):
            if ff[i].bounded:
                fi = ff[i]
                eer = Graph.reverseEdges(ff[i].edges)
                for j in range(i+1, len(ff)):
                    fj = ff[j]
                    if fj.bounded and disjointLists(eer,fj.edges) and (fi,fj) not in answerSet and (fj,fi) not in answerSet:
                        answerSet.add((fi,fj))
    if len(answerSet) == 0:
        answerText = "None"
    elif len(answerSet) > 6:
        return failureOutput
    else:
        answerText = FacePairCollection2Text(answerSet)
    return question, answerText, answerSet, 1+len(answerSet)


# #                          QUESTIONS 6 & 7
# def Question6(map):
#     global answerSet
#     question = "Which pairs of regions, if any, share two or more disconnected edges? " 
#     question += "Do not include the outside of the frame.\n"
#     answerSet = set()
#     for f in map.faces[1:]:
#         Question6A(f,False)
#     if len(answerSet)==0:
#         return failureOutput
#     return question, FacePairCollection2Text(answerSet), answerSet, 1+len(answerSet)

def Question7(map):
    global answerSet
    question = "Which regions meet the outside of the frame " 
    question += "along two or more disconnected edges?\n\n"
    question += none_answer_def
    answerSet = set() 
    Question6A(map.faces[0],True)
    return question, Faces2Text(answerSet), answerSet, 1+len(answerSet)



def Question6A(f,isFrame):
    global answerSet
    ee = f.edges
    oppfaces = [ee[0].reverse.leftFace]
    for i in range(1,len(ee)):
        opp = ee[i].reverse.leftFace
        if (opp.num > f.num and opp in oppfaces and   # Avoid finding the same pair in opposite order
              opp != ee[i-1].reverse.leftFace):
             if oppfaces.index(opp)==0:
                 for k in range(i+1,len(ee)):
                     if ee[k].reverse.leftFace != opp:
                         if isFrame:
                             answerSet.add(opp)
                         else:
                             answerSet.add((f,opp))
             elif isFrame:
                 answerSet.add(opp)
             else:
                 answerSet.add((f,opp))
        oppfaces += [opp]

#                          QUESTIONS 8 and 9
 
def Question8(map,k):
    question = "Which regions have " + str(k) + " edges?\n\n" 
    question += none_answer_def
    answerSet = set()
    for f in map.faces:
        if f.bounded and f.numSides == k:
            answerSet.add(f)
    return question, Faces2Text(answerSet), answerSet, 1+len(answerSet)

def Question9(f):
    question = "How many edges does region " + f.letter + " have?"
    k = f.numSides
    return question, str(k), k, 1+k


#                          QUESTION 10

def IndexedLabels(prefix, count):
    digits = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    return [prefix + str(i + 1).translate(digits) for i in range(count)]


def JoinNames(names):
    return (" and ".join(names) if len(names) <= 2
            else ", ".join(names[:-1]) + ", and " + names[-1])


def Question10(vp, vu, vv=None, vw=None, codeP=None, codeU=None, codeV=None, codeW=None):
    """Accept legacy inputs or (reference, candidate_list, description_codes)."""
    targets, codes = (list(vu), list(vv)) if isinstance(vu, (list, tuple)) else ([vu, vv, vw], [codeP, codeU, codeV, codeW])
    vertices = [vp] + targets
    if len(targets) < 2 or len(codes) != len(vertices) or not distinct(vertices):
        return failureOutput
    labels = IndexedLabels("v", len(vertices))
    ordered = sorted(range(len(targets)), key=lambda i: Graph.pointDist(vp.p, targets[i].p))
    dists = [Graph.pointDist(vp.p, targets[i].p) for i in ordered]
    q = Question10Quality(dists)
    if q==0:
        return failureOutput  
    question = LetVerticesBeText(vertices, labels, codes)
    if question == "":
        return failureOutput                
    question += "\nOrder " + JoinNames(labels[1:]) + " from closest to farthest from v₁."
    answerText = "[" + ", ".join(labels[i + 1] for i in ordered) + "]"
    return question, answerText, [targets[i] for i in ordered], q


      
def Question10Quality(dists):
    if dists[0] == 0:
        return 0
    ratios = [b / a for a, b in zip(dists, dists[1:])]
    if any(ratio < MIN_REFERENCE_DISTANCE_RATIO for ratio in ratios):
        return 0
    else:
        return sum(ratios)

    


def Q10VerticesTexts(v1,v2,count):
    match count:
          case 0:
             v1Name = "a"
             v2Name = "b"
             dName = "x"
          case 1:
             v1Name = "c"
             v2Name = "d"
             dName = "y"
          case 2:
             v1Name = "p"
             v2Name = "q"
             dName = "z"
    vTexts1 = vertexIdentifiers(v1)
    vTexts2 = vertexIdentifiers(v2)
    texts = []
    for te1 in vTexts1:
        for te2 in vTexts2:
            text = "Let " + v1Name + " be " + te1 + ".\n" 
            text += "Let " + v2Name + " be " + te2 + ".\n"  
            text += "Let " + dName + " be the distance from " + v1Name + " to " +  v2Name + ".\n"
            texts = texts + [text]
    return texts

#                          QUESTION 11

def Question11(fa,codes):  
    global smallAng
    vvs = fa.trueVertices[1:]
    n = len(vvs)
    if n < 3 or len(codes) != n:
        return failureOutput
    angles = []
    for v in vvs:
        angles += [Graph.angleAtFace(v,fa)]
    angles, indices = parallelSort(angles,list(range(len(vvs))))
    quality = Q11Quality(angles,n)
    if quality == 0:
        return failureOutput  
    subscript_digits = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    angle_labels = ["a" + str(i + 1).translate(subscript_digits) for i in range(n)]
    question = "Region " + fa.letter + " has " + str(n) + " interior angles, labeled as follows: "
    for i in range(n):
        vName = identifyVertexForQ11(vvs[i],fa,codes[i])
        if vName == "":
            return failureOutput
        question += ("(" + str(i + 1) + ") " + angle_labels[i] +
                     " is the angle at " + vName)
        if i == n - 1:
            question += ". "
        elif i == n - 2:
            question += "; and "
        else:
            question += "; "
    question += ("Order angles " + ", ".join(angle_labels[:-1]) +
                 ", and " + angle_labels[-1] +
                 " from smallest to largest." + int_angle_def)
    answerList = [vvs[index] for index in indices]
    answerText = "[" + ", ".join(angle_labels[index] for index in indices) + "]"
    return question, answerText, answerList, quality
   
def Q11Quality(angles,n):
    quality = 7
    for i in range(n-1):
         diff = angles[i+1] - (angles[i] + (10*np.pi/180))
         if diff < 0:    
             return 0
         else:
            if diff < quality:
               quality = diff
    return quality


def Question12(va, vb, code, map):
    """
    Question 12: Extend an edge 'e1' into an infinite line L1 and list 
    the regions it passes through in sequence.
    Uses the 'Midpoint Sampling' logic for high robustness.
    """
    # 1. Validation: Do not extend edges that are part of the map boundary frame
    if BoundaryEdge(va.p, vb.p, map.bounds):
        return failureOutput
    
    # 2. Identify the edge using an e-number label plus a human-readable description.
    texts = identifyEdgeTexts(va, vb)
    print(f"DEBUG: Original Edge Points: ({va.p.x}, {va.p.y}) to ({vb.p.x}, {vb.p.y})")
    print(f"DEBUG: Edge Label Found: {texts}")
    if not texts:
        return failureOutput
    edge_label = "e₁"
    line_label = "L1"
        
    # 3. Calculate intersections with the frame to simulate an "infinite" line
    pa_ext, pb_ext = GetFrameIntersections(va.p, vb.p, map.bounds)
    print(f"DEBUG: Extended Line Endpoints: {pa_ext}, {pb_ext}")

    # Thresholds for the Robustness Check
    EPSILON_THRESHOLD = 0.0005
    VISUAL_THRESHOLD = 0.06

    # 4. Get the "Absolute Truth" path (mathematical sequence)
    true_path = TraceSegment(pa_ext, pb_ext, map, min_dist=EPSILON_THRESHOLD)
    
    # 5. Get the "Visually Robust" path (what is clearly seen)
    robust_path = TraceSegment(
        pa_ext, pb_ext, map, min_dist=VISUAL_THRESHOLD,
        offset_dist=0.012 * np.hypot(*map.bounds),
        sample_fractions=(0.25, 0.5, 0.75),
    )

    # 6. REJECTION LOGIC (Hard Rejection)
    true_letters = [f.letter for f in true_path]
    robust_letters = [f.letter for f in robust_path]

    if not true_letters or true_letters != robust_letters:
        return failureOutput

    # The line has no intrinsic direction, so Q12 uses an unordered set rather
    # than a path sequence for both its machine-readable and text answers.
    unique_faces = set(true_path)
    if any(not assess_line_polygon(
            [(v.p.x, v.p.y) for v in face.vertices],
            (va.p.x, va.p.y), (vb.p.x, vb.p.y))['acceptable']
           for face in unique_faces):
        return failureOutput
    unique_letters = sorted(f.letter for f in unique_faces)

    # 6. Formulate the final question text
    question = (f"Let {edge_label} be {decode(texts, code)}. "
                f"Extend {edge_label} in both directions to form straight line {line_label}. "
                f"Which distinct regions’ interiors does {line_label} pass through?\n\n")
    question += pass_interior_def
    question += none_answer_def

    # Format the answer as a set {A, B, C}
    answer_text = "{" + ", ".join(unique_letters) + "}"
    
    # Quality based on unique regions
    quality = 1.0 + (len(unique_letters) * 0.5)
    
    return question, answer_text, unique_faces, quality

def GetFrameIntersections(p1, p2, bounds):
    """
    Extends the segment p1-p2 to the boundaries of the box defined by bounds.
    Returns two points on the frame.
    """
    maxX, maxY = bounds
    dx = p2.x - p1.x
    dy = p2.y - p1.y
    
    t_values = []
    
    if abs(dx) > 1e-9:
        t_values.append(-p1.x / dx)
        t_values.append((maxX - p1.x) / dx)
    
    if abs(dy) > 1e-9:
        t_values.append(-p1.y / dy)
        t_values.append((maxY - p1.y) / dy)
        
    valid_pts = []
    for t in t_values:
        px = p1.x + t * dx
        py = p1.y + t * dy
        if -1e-5 <= px <= maxX + 1e-5 and -1e-5 <= py <= maxY + 1e-5:
            valid_pts.append(Graph.Vector(px, py))
            
    if len(valid_pts) < 2:
        return p1, p2  # Fallback
        
    p_start = valid_pts[0]
    p_end = max(valid_pts, key=lambda p: Graph.vecDist(p_start, p))
    
    return p_start, p_end

def BoundaryEdge(pa, pb, bounds):
    """
    Checks if the segment formed by points pa and pb lies entirely on the 
    frame boundary (the edges of the diagram).
    """
    bigX, bigY = bounds
    eps = 0.001

    on_left = (abs(pa.x) < eps and abs(pb.x) < eps)
    on_right = (abs(pa.x - bigX) < eps and abs(pb.x - bigX) < eps)
    on_bottom = (abs(pa.y) < eps and abs(pb.y) < eps)
    on_top = (abs(pa.y - bigY) < eps and abs(pb.y - bigY) < eps)

    if pa == pb or on_left or on_right or on_bottom or on_top:
        return True
        
    return False
                          




#                          QUESTION 13-15

def Question13(v, code):
    possIDs = []
    for f in v.faces:
        if not f.bounded:
            return failureOutput
        possIDs += faceExtremeVertexID(v, f, True)

    if not possIDs:
        return failureOutput

    id = decode(possIDs, code)
    question = "Let v₁ be " + id + ". Which regions meet at v₁?"

    answerNames = sorted([f.letter for f in v.faces if f.bounded])
    answerText = "{" + ", ".join(answerNames) + "}"

    return question, answerText, answerNames, len(answerNames)
    

def Question14(fa, fb=None):
    regions = list(fa) if isinstance(fa, (list, tuple)) else [fa, fb]
    fu = FaceUnion(*regions)
    if fu==False:
        return failureOutput
    question = UnionTextMany(regions, 'U')
    question += "How many edges does U have? \n"
    question += union_def
    return question, str(fu.numSides), fu.numSides, fu.numSides + len(fu.edges) 

def Question15(fa,fb,map):
    regions = list(fa) if isinstance(fa, (list, tuple)) else [fa, fb]
    fu = FaceUnion(*regions)
    if fu==False:
        return failureOutput
    question = UnionTextMany(regions, 'U')
    question += "Which regions share an edge with U?\n\n"
    question += "A region that touches U only at a vertex does not count.\n"
    question += union_def
    question += none_answer_def
    answerSet = set()
    for e in fu.edges:
        f = e.reverse.leftFace
        if f not in regions and f.bounded:
            answerSet.add(f)
    answerText = Faces2Text(answerSet)
    return question, answerText, answerSet, len(answerSet)

#                          QUESTION 16

def Question16(faces,map):
    # With exactly three bounded regions, comparing the union of two against
    # the third is almost a complement-of-the-frame observation rather than a
    # meaningful area-composition task.
    if len([face for face in map.faces if face.bounded]) == 3:
        return failureOutput
    # This question uses one union only, so the union can be named
    # consistently with every other union question.
    if sum(type(f) is list for f in faces) != 1:
        return failureOutput
    newFaces = []
    question = ""
    for f in faces:
        if type(f) is list:
            regions = f
            f = FaceUnion(*regions)
            if f==False:
                return failureOutput
            f.letter = 'U'
            question += UnionTextMany(regions, f.letter)
        newFaces += [f]
    letters = [f.letter for f in newFaces]
    if len(letters) == 1:
        region_text = letters[0]
    elif len(letters) == 2:
        region_text = letters[0] + " and " + letters[1]
    else:
        region_text = ", ".join(letters[:-1]) + ", and " + letters[-1]
    question += "Order regions " + region_text + " from smallest to largest by area.\n"
    question += union_def
    areas = []
    for f in newFaces:
        areas += [f.area]
    areas, newFaces = parallelSort(areas,newFaces)
    for i in range(len(areas)-1):
        if areas[i+1] < areas[i]*1.3:
            return failureOutput 
    return question, Faces2Text(newFaces), newFaces, len(newFaces)


# # ==========================================
# #                          QUESTION 17
# # ==========================================
# def Question17(fa, fb):
#     """
#     Checks if the union of two adjacent regions is convex.
#     Returns: (question, answerText, is_convex, quality)
#     """
#     if fa == fb or not fa.bounded or not fb.bounded or fa.num == 0 or fb.num == 0:
#         return None, None, False, 0.0

#     # FaceUnion is your helper that merges the geometry of two faces
#     fu = FaceUnion(fa, fb)
    
#     if fu == False:
#         # This usually means they aren't actually adjacent
#         return None, None, False, 0.0

#     # fu.convex is a boolean calculated by your computeConvex function
#     is_convex = fu.convex
    
#     # Updated wording: "Let U be the union..."
#     question = f"Let U be the union of regions {fa.letter} and {fb.letter}. Is U convex? \n"
#     question += union_def
#     question += convex_def
#     answerText = "Yes" if is_convex else "No"
#     quality = 1.0
    
#     return question, answerText, is_convex, quality


def Question18(va, vb, codeA, codeB, map):
    """
    Question 18: Travel in a straight line from point v₁ to point v₂.
    Lists the regions passed through in sequence, including duplicates.
    """
    # 1. Validation: Ensure points are distinct and not sharing a face
    if va == vb:
        return failureOutput
    for f in va.faces:
        if f in vb.faces:
            return failureOutput

    # 2. Generate vertex identification text
    question_init = LetVerticesBeText([va, vb], ['v₁', 'v₂'], [codeA, codeB])
    if question_init == "":
        return failureOutput

    # 3. Use TraceSegment to find the sequence of regions
    EPSILON_THRESHOLD = 0.0005 
    VISUAL_THRESHOLD = 0.06    

    true_path = TraceSegment(va.p, vb.p, map, min_dist=EPSILON_THRESHOLD)
    robust_path = TraceSegment(
        va.p, vb.p, map, min_dist=VISUAL_THRESHOLD,
        offset_dist=0.012 * np.hypot(*map.bounds),
        sample_fractions=(0.25, 0.5, 0.75),
    )

    # 4. REJECTION LOGIC
    true_letters = [f.letter for f in true_path]
    robust_letters = [f.letter for f in robust_path]

    if not true_letters or true_letters != robust_letters:
        return failureOutput

    # 5. Formulate Question Text
    question = question_init
    question += "Consider the straight line segment from v₁ to v₂. List, in order, "
    question += "the regions whose interiors the segment passes through.\n\n"
    question += (
        "If the segment only touches or runs along a region’s boundary without entering "
        "its interior, do not include that region. If it enters the same region more than "
        "once, list that region each time.\n"
    )

    # 6. Format Answer
    answer_text = "[" + ", ".join(true_letters) + "]"
    
    quality_score = len(true_letters) * 1.0
    
    return question, answer_text, true_path, quality_score

#                          QUESTION 19
def Question19(va, direction, code, map):
    """
    Question 19: Travel from vertex v₁ in a specified cardinal direction 
    (Up, Down, Left, Right) until hitting the frame.
    """
    # 1. Basic Check: Ensure the movement is valid
    if not Q19Check(va, direction, map):
        return failureOutput
        
    vName = identifyVertex(va, code)
    if vName == "":
        return failureOutput  

    # 2. Find the target point on the frame based on direction
    pa = va.p
    pb = Q19OtherEnd(pa, direction, map.bounds)

    # 3. Use TraceSegment with Dual-Threshold Robustness Check
    EPSILON_THRESHOLD = 0.0005 
    VISUAL_THRESHOLD = 0.06    

    true_path = TraceSegment(pa, pb, map, min_dist=EPSILON_THRESHOLD)
    robust_path = TraceSegment(
        pa, pb, map, min_dist=VISUAL_THRESHOLD,
        offset_dist=0.012 * np.hypot(*map.bounds),
        sample_fractions=(0.25, 0.5, 0.75),
    )

    # 4. REJECTION LOGIC
    true_letters = [f.letter for f in true_path]
    robust_letters = [f.letter for f in robust_path]

    if not true_letters or true_letters != robust_letters:
        return failureOutput

    # 5. Formulate Question Text
    phrase1, phrase2 = Q19DirectionPhrases(direction)
    question = (f"Let v₁ be {vName}. Starting at v₁, travel {phrase1} "
                f"until you reach {phrase2} of the frame. "
                f"List the regions whose interiors you pass through, in the order encountered.\n\n")
    question += pass_interior_def
    question += multiple_times_def

    # 6. Format Answer
    answer_text = "[" + ", ".join(true_letters) + "]"
    
    quality_score = len(true_letters) * 1.0
    
    return question, answer_text, true_path, quality_score

def Q19Check(va,direction,map):
    if va.num < 4:
         return False
    if map.faces[0] not in va.faces:
        return True
    (bigX,bigY) = map.bounds
    return ((direction == 0 and va.p.x == 0) or (direction == 1 and va.p.y == 0) or
            (direction == 2 and va.p.x == bigX) or (direction == 3 and va.p.y == bigY))

def Q19DirectionPhrases(direction):
    match direction:
        case 0: 
             return "horizontally to the right", "the right edge"
        case 1: 
             return "vertically upward", "the top edge"
        case 2: 
             return "horizontally to the left", "the left edge"
        case 3: 
             return "vertically downward", "the bottom edge"

def Q19OtherEnd(p,direction,bounds):
    maxX, maxY = bounds
    match direction:
        case 0:
             return Graph.Vector(maxX,p.y)
        case 1:
             return Graph.Vector(p.x,maxY)
        case 2:
             return Graph.Vector(0,p.y)
        case 3:
             return Graph.Vector(p.x,0)




#                          QUESTION 20-21

def Question20(va, vb, vc, direction=None, codeA=None, codeB=None, codeC=None):
    """Accept legacy inputs or (vertices, direction, description_codes)."""
    if isinstance(va, (list, tuple)):
        vertices, direction, codes = list(va), vb, list(vc)
    else:
        vertices, codes = [va, vb, vc], [codeA, codeB, codeC]
    if len(vertices) < 2 or len(codes) != len(vertices) or not distinct(vertices):
        return failureOutput
    labels = IndexedLabels("v", len(vertices))
    question = LetVerticesBeText(vertices, labels, codes)
    if question == "":
        return failureOutput
    question += "\nOrder " + JoinNames(labels) + " from "
    if direction == 0:
        c = [v.p.x for v in vertices]
        question += "left to right."
    else:
        # Ascending sort of negative heights gives the fixed top-to-bottom order.
        c = [-v.p.y for v in vertices]
        question += "top to bottom."
    ordered = sorted(range(len(vertices)), key=lambda i: c[i])
    c = [c[i] for i in ordered]
    vvs, names = [vertices[i] for i in ordered], [labels[i] for i in ordered]
    quality = min(b - a for a, b in zip(c, c[1:]))
    if quality < 0.05:
       return failureOutput  
    answerText = "[" + ", ".join(names) + "]"
    return question, answerText, vvs, quality

def Question21(va,vb,vc, codeA, codeB, codeC):
    global smallAng
    if not distinct([va,vb,vc]):
        return failureOutput
    # Orientation questions should require at least one vertex from inside the
    # diagram. Three frame vertices reduce the task to reading the outer box
    # and do not exercise the compositional vertex-finding workflow.
    if all(frameEdgeForVertex(v) is not None for v in (va, vb, vc)):
        return failureOutput
    question = LetVerticesBeText([va,vb,vc],['v₁','v₂','v₃'],[codeA,codeB,codeC]) 
    if question == "":
        return failureOutput
    question += "Following the cycle v₁ → v₂ → v₃ → v₁, is the direction clockwise or counterclockwise?"
    angleAtA = Graph.signedAngle(vc.p,va.p,vb.p)
    angleAtB = Graph.signedAngle(va.p,vb.p,vc.p)
    angleAtC = Graph.signedAngle(vb.p,vc.p,va.p)
    if np.pi-max(abs(angleAtA),abs(angleAtB),abs(angleAtC)) < smallAng:
        return failureOutput
    if angleAtB > 0:
       answerText = "clockwise"
       answer = -1
    else:
       answerText = "counterclockwise"
       answer = 1
    angleAtB = abs(angleAtB)
    angleAtC = abs(Graph.signedAngle(vb.p,vc.p,va.p))
    angleAtA = abs(Graph.signedAngle(vc.p,va.p,vb.p))
    quality = np.pi - max(angleAtA, angleAtB, angleAtC)
    if min(quality, angleAtA, angleAtB, angleAtC) < smallAng:
       return failureOutput
    return question, answerText, answer, quality

#                          QUESTION 22

def Question22(va,vb,vc,vd,codeA,codeB,codeC,codeD):
    if not distinct([va,vb,vc,vd]):
        return failureOutput
    question = LetVerticesBeText([va,vb,vc,vd],['v₁','v₂','v₃','v₄'],             
                                   [codeA,codeB,codeC,codeD])
    if question == "":
        return failureOutput
    question += "\nDoes the line segment between v₁ and v₂ cross "
    question += "the line segment between v₃ and v₄?"
    crosses, quality = CrossLines(va.p,vb.p,vc.p,vd.p)
    if (quality == 0):
        return failureOutput
    if crosses:
        return question, "Yes", True, quality
    return question, "No", False, quality

def CrossLines(pa,pb,pc,pd):
    nab = Graph.UnitNormal(pa,pb)
    ncd = Graph.UnitNormal(pc,pd)
    dota = Q22DotProd(pa,pc,ncd)
    dotb = Q22DotProd(pb,pc,ncd)
    dotc = Q22DotProd(pc,pa,nab)
    dotd = Q22DotProd(pd,pa,nab)    
    if (dota*dotb < 0) and (dotc*dotd) < 0:
       answer = True
       quality = min(abs(dota),abs(dotb),abs(dotc),abs(dotd))
    else: 
        answer = False
        if (dota*dotb < 0):
           quality = min(abs(dotc),abs(dotd))
        elif (dotc*dotd < 0):
           quality = min(abs(dota),abs(dotb))
        else:
           quality = max(min(abs(dotc),abs(dotd)),min(abs(dota),abs(dotb)))
    if quality < 0.02:
        quality = 0
    return answer,quality

   

def Q22DotProd(p1,p2,n):
    return ((p1.x-p2.x)*n.x) + ((p1.y-p2.y)*n.y)



#                          QUESTION 23
def Question23(dir,map):
    if dir == 0:
       d1, d2 = "leftmost", "rightmost"
    else:
       d1, d2 = "bottommost", "topmost"
    question = "Which pairs of regions share a vertex that is the " + d1
    question += " vertex of one region and the " + d2 + " vertex of the other?\n\n"
    question += none_answer_def
    facePairs = Q23Compute(map,dir)
    answerText = FacePairCollection2Text(facePairs)
    if len(facePairs) > 6:
        return failureOutput
    return question, answerText, facePairs, 1+len(facePairs)

def Q23Compute(map,dir):
    # Vertex.num is not guaranteed to remain contiguous after topology edits,
    # so key the buckets by the actual vertex objects rather than list indices.
    extremeVertices = {v: [set(), set()] for v in map.vertices}
    for face in map.faces[1:]:
        va,vb = ExtremeVerticesOfFace(face,dir)
        if va is not None:
            extremeVertices.setdefault(va, [set(), set()])[0].add(face)
        if vb is not None:
            extremeVertices.setdefault(vb, [set(), set()])[1].add(face)
    facePairs = set()
    for pair in extremeVertices.values():
        valid_combinations = {p for p in product(pair[0], pair[1]) if p[0] != p[1]}
        facePairs.update(valid_combinations)
    return facePairs

def ExtremeVerticesOfFace(face,dir):
    """Return visually distinct min/max vertices, or None when too close."""
    vertices = face.vertices[:-1]  # omit the repeated closing vertex
    if len(vertices) < 2:
        return None, None
    coordinate = (lambda v: v.p.x) if dir == 0 else (lambda v: v.p.y)
    ordered = sorted(vertices, key=coordinate)
    min_vertex = (ordered[0]
                  if coordinate(ordered[1]) - coordinate(ordered[0]) >= extremeVertexGap
                  else None)
    max_vertex = (ordered[-1]
                  if coordinate(ordered[-1]) - coordinate(ordered[-2]) >= extremeVertexGap
                  else None)
    return min_vertex, max_vertex

#                          QUESTION 24

def Question24(fa,fb,fc):
    if SharesVertex(fa,[fb,fc]):
        return failureOutput
    if not distinct([fa,fb,fc]):
        return failureOutput
    question = "Which region is closer to "  + fa.letter + ": " 
    question += fb.letter + " or " + fc.letter + "? " 
    question += "\n\nThe distance between two regions is defined as the distance between their closest points.\n"
    dab = Graph.distBetweenFaces(fa,fb)
    dac = Graph.distBetweenFaces(fa,fc)
    if dab < dac:
        answer,close,far = fb,dab,dac
    else:
        answer,close,far = fc,dac,dab
    if far < MIN_REFERENCE_DISTANCE_RATIO*close:
        return failureOutput
    elif far > 2*close:
        quality = 2
    else:
        quality = far/close
    return question, answer.letter, answer, quality




#                          QUESTION 25
# ==========================================
def Question25(face, map_bounds):
    """
    Checks if a region shares a SEGMENT (edge) with the frame.
    Returns: (str, str, bool, float)
    """
    if not face or not hasattr(face, 'vertices'):
        return None, None, False, 0.0
        
    maxX, maxY = map_bounds
    tol = 0.001 
    
    def endpoints_on_same_frame_side(va, vb):
        ax, ay = va.p.x, va.p.y
        bx, by = vb.p.x, vb.p.y
        return (abs(ax) < tol and abs(bx) < tol or
                abs(ax - maxX) < tol and abs(bx - maxX) < tol or
                abs(ay) < tol and abs(by) < tol or
                abs(ay - maxY) < tol and abs(by - maxY) < tol)

    touches_edge = any(
        endpoints_on_same_frame_side(face.vertices[i], face.vertices[i + 1])
        for i in range(len(face.vertices) - 1)
    )
            
    question = (f"Does any edge of region {face.letter} lie on the frame?\n\n"
                "Touching the frame only at a vertex does not count.")
    answerText = "Yes" if touches_edge else "No"
    quality = 1.0 
    
    return question, answerText, touches_edge, quality

#                          QUESTION 26
def Question26(map):
    """Counts the total number of labeled, bounded regions."""
    regions = [f for f in map.faces if f.bounded]
    num_regions = len(regions)
    
    question = "How many labeled regions are there in the diagram?"
    answerText = str(num_regions)
    
    # Quality: Higher complexity (more faces) yields higher quality
    quality = num_regions / 5.0 
    return question, answerText, num_regions, quality

# ==========================================
#                          QUESTION 27
# ==========================================
def Question27(res_map):
    """
    Identifies the region with the largest area.
    Ensures the difference between the largest and second largest 
    is visually distinguishable.
    """
    # Filter for internal, bounded regions only (skipping Face 0/@)
    regions = [f for f in res_map.faces if f.bounded and f.num > 0]
    
    if not regions:
        return None, None, None, 0.0
        
    # Sort regions by area in descending order
    sorted_regions = sorted(regions, key=lambda f: f.area, reverse=True)
    
    if len(sorted_regions) > 1 and sorted_regions[0].area < sorted_regions[1].area * 1.3:
        return None, None, None, 0.0

    max_face = sorted_regions[0]
    
    question = "Which region has the largest area?"
    answer_text = max_face.letter
    
    return question, answer_text, max_face, 1.0


#                          QUESTION 28
# ==========================================
def Question28(fa, fb):
    """
    Determines if fa is clearly above or below fb by comparing vertical bounds.
    Uses a 0.05 buffer to ensure the spatial relationship is visually obvious.
    """
    if fa == fb or not fa.bounded or not fb.bounded or fa.num == 0 or fb.num == 0:
        return None, None, None, 0.0
    
    # BoundingBox (fa.box) index map: [0]:minX, [1]:maxX, [2]:minY, [3]:maxY
    a_min_y, a_max_y = fa.box[2], fa.box[3]
    b_min_y, b_max_y = fb.box[2], fb.box[3]

    if a_min_y > b_max_y + 0.05: 
        answerText = "above"
        gap = a_min_y - b_max_y
    elif a_max_y < b_min_y - 0.05:
        answerText = "below"
        gap = b_min_y - a_max_y
    else:
        return None, None, None, 0.0

    question = f"Is region {fa.letter} entirely above or entirely below region {fb.letter}?"
    quality = 1.0 + gap
    
    return question, answerText, answerText, quality

def Question29(fe, fb, map, samples=400):
    """
    Question 25-29 Style: Find max intermediate regions.
    Rejects the question if the result depends on 'scraping' (dist < 0.05).
    """
    if fe == fb or not fe.bounded or not fb.bounded:
        return failureOutput

    max_robust_count = 0
    VISUAL_THRESHOLD = 0.15
    EPSILON_THRESHOLD = 0.0005 

    # Graph.randomPointInFace uses NumPy's global RNG. Isolate Q29's sampling
    # so that the same question is reproducible and does not change the random
    # state used by the rest of the question generator.
    random_state = np.random.get_state()
    np.random.seed(29029)
    try:
        for _ in range(samples):
            pa = Graph.randomPointInFace(fe, True)
            pb = Graph.randomPointInFace(fb, True)

            true_path = TraceSegment(pa, pb, map, min_dist=EPSILON_THRESHOLD)
            true_set = {f.letter for f in true_path if f != fe and f != fb}
            true_count = len(true_set)

            robust_path = TraceSegment(pa, pb, map, min_dist=VISUAL_THRESHOLD)
            robust_set = {f.letter for f in robust_path if f != fe and f != fb}
            robust_count = len(robust_set)

            if true_count != robust_count:
                return failureOutput

            if robust_count > max_robust_count:
                max_robust_count = robust_count
    finally:
        np.random.set_state(random_state)

    if max_robust_count == 0:
        return failureOutput

    question = (f"Consider all possible straight line segments connecting a point in the interior of region {fe.letter} "
                f"to a point in the interior of region {fb.letter}. "
                f"What is the maximum number of distinct regions, excluding regions {fe.letter} and {fb.letter}, "
                f"that such a line segment can pass through?\n\n")
    question += pass_interior_def

    return question, str(max_robust_count), max_robust_count, 1.0 + (max_robust_count * 0.5)


#                          COMPOSITIONAL QUESTIONS 30-34

def Question30(fa, fb, clockwise=True):
    """Trace the outside boundary of a connected union."""
    regions = list(fa) if isinstance(fa, (list, tuple)) else [fa, fb]
    fu = FaceUnion(*regions)
    if fu is False:
        return failureOutput
    vertices = list(fu.trueVertices[1:])
    if not vertices:
        return failureOutput
    min_y = min(vertex.p.y for vertex in vertices)
    starts = [vertex for vertex in vertices if abs(vertex.p.y - min_y) < epsilon]
    if len(starts) != 1:
        return failureOutput
    start = starts[0]
    # Exact uniqueness is not enough for a human-facing diagram: reject an
    # almost-tied second-lowest corner and tiny/notch-like starting geometry.
    second_y = sorted(vertex.p.y for vertex in vertices)[1]
    if second_y - min_y < extremeVertexGap:
        return failureOutput
    incoming = next((edge for edge in fu.edges if edge.head == start), None)
    outgoing = next((edge for edge in fu.edges if edge.tail == start), None)
    if incoming is None or outgoing is None:
        return failureOutput
    minimum_incident_length = 0.08 * np.sqrt(2.0)
    if min(
        Graph.pointDist(incoming.tail.p, start.p),
        Graph.pointDist(start.p, outgoing.head.p),
    ) < minimum_incident_length:
        return failureOutput
    start_angle = Graph.angleAtFace(start, fu)
    if abs(start_angle - np.pi) < np.deg2rad(20):
        return failureOutput
    answer = Question30Compute(fu, start, not clockwise)
    if not answer:
        return failureOutput
    question = UnionTextMany(regions, "U")
    question += "Let v₁ be the bottommost vertex of U. "
    question += "Starting at v₁, trace the boundary of U clockwise until you return to v₁. "
    question += "List, in order, the regions on the other side of U’s boundary.\n\n"
    question += outside_def
    question += "If you leave a region and encounter it again later, list it again.\n"
    question += "Contact at a single vertex does not count.\n"
    return question, Faces2Text(answer), answer, len(answer)


def Question30Compute(face, start, counterclockwise):
    """Boundary-neighbor sequence for a pseudo-face union."""
    start_index = next(
        (index for index, edge in enumerate(face.edges) if edge.tail == start),
        None,
    )
    if start_index is None:
        return []
    ordered_edges = face.edges[start_index:] + face.edges[:start_index]
    answer = []
    for edge in ordered_edges:
        neighbor = edge.reverse.leftFace
        if not answer or answer[-1] != neighbor:
            answer.append(neighbor)
    if not counterclockwise:
        answer.reverse()
    return answer


def Question31(va, vb, code, map):
    """Extend a described edge, then maximize edge count over crossed regions."""
    if BoundaryEdge(va.p, vb.p, map.bounds):
        return failureOutput
    descriptions = identifyEdgeTexts(va, vb)
    if not descriptions:
        return failureOutput
    pa, pb = GetFrameIntersections(va.p, vb.p, map.bounds)
    true_path = TraceSegment(pa, pb, map, min_dist=0.0005)
    robust_path = TraceSegment(
        pa, pb, map, min_dist=0.06,
        offset_dist=0.012 * np.hypot(*map.bounds),
        sample_fractions=(0.25, 0.5, 0.75),
    )
    true_faces = set(true_path)
    if not true_faces or true_faces != set(robust_path):
        return failureOutput
    if len(true_faces) < 3:
        return failureOutput
    if any(not assess_line_polygon(
            [(v.p.x, v.p.y) for v in face.vertices],
            (va.p.x, va.p.y), (vb.p.x, vb.p.y))['acceptable']
           for face in true_faces):
        return failureOutput
    max_sides = max(face.numSides for face in true_faces)
    winners = [face for face in true_faces if face.numSides == max_sides]
    if len(winners) != 1:
        return failureOutput
    second_sides = sorted((face.numSides for face in true_faces), reverse=True)[1]
    if max_sides - second_sides not in (1, 2):
        return failureOutput
    question = f"Let e₁ be {decode(descriptions, code)}. "
    question += "Extend e₁ in both directions to form straight line L1. "
    question += ("Among the regions whose interiors L1 passes through, which region "
                 "has the greatest number of edges?\n\n")
    question += pass_interior_def
    return question, winners[0].letter, winners[0], 1.0 + len(true_faces)


def Question32(face):
    """Find the largest-area edge neighbor of a region."""
    neighbors = {
        edge.reverse.leftFace for edge in face.edges
        if edge.reverse.leftFace and edge.reverse.leftFace.bounded
    }
    if len(neighbors) < 2:
        return failureOutput
    ordered = sorted(neighbors, key=lambda item: item.area, reverse=True)
    ratio = ordered[0].area / ordered[1].area
    if not 1.15 <= ratio <= 1.6:
        return failureOutput
    question = (f"Consider all regions that share an edge with region {face.letter}. "
                "Among those regions, which has the largest area?")
    return question, ordered[0].letter, ordered[0], 1.0 + len(neighbors)


def Question33(fa, fb, fc):
    """Compare the edge count of a union with another region."""
    regions = list(fa) if isinstance(fa, (list, tuple)) else [fa, fb]
    if fc in regions:
        return failureOutput
    fu = FaceUnion(*regions)
    if fu is False:
        return failureOutput
    same = fu.numSides == fc.numSides
    question = UnionTextMany(regions, "U")
    question += f"Do U and region {fc.letter} have the same number of edges?"
    return question, "Yes" if same else "No", same, fu.numSides + fc.numSides


def Question34(fc, fd, vc, vd, map):
    """Intersect the sets of regions crossed by two cardinal rays."""
    leftmost = [v for v in fc.trueVertices[1:] if abs(v.p.x - vc.p.x) < epsilon]
    topmost = [v for v in fd.trueVertices[1:] if abs(v.p.y - vd.p.y) < epsilon]
    if len(leftmost) != 1 or len(topmost) != 1:
        return failureOutput
    right_end = Q19OtherEnd(vc.p, 0, map.bounds)
    down_end = Q19OtherEnd(vd.p, 3, map.bounds)
    true_right = TraceSegment(vc.p, right_end, map, min_dist=0.0005)
    true_down = TraceSegment(vd.p, down_end, map, min_dist=0.0005)
    robust_right = TraceSegment(
        vc.p, right_end, map, min_dist=0.06,
        offset_dist=0.012 * np.hypot(*map.bounds), sample_fractions=(0.25, 0.5, 0.75),
    )
    robust_down = TraceSegment(
        vd.p, down_end, map, min_dist=0.06,
        offset_dist=0.012 * np.hypot(*map.bounds), sample_fractions=(0.25, 0.5, 0.75),
    )
    if [f.letter for f in true_right] != [f.letter for f in robust_right]:
        return failureOutput
    if [f.letter for f in true_down] != [f.letter for f in robust_down]:
        return failureOutput
    answer = set(true_right) & set(true_down)
    if not answer:
        return failureOutput
    if len(set(true_right)) < 3 or len(set(true_down)) < 3:
        return failureOutput
    question = f"Let v₁ be the leftmost vertex of {fc.letter}. From v₁, extend a horizontal ray to the right. "
    question += f"Let v₂ be the topmost vertex of {fd.letter}. From v₂, extend a vertical ray downward. "
    question += "Which regions’ interiors are crossed by both rays?\n\n"
    question += pass_interior_def + none_answer_def
    return question, Faces2Text(answer), answer, 1.0 + len(set(true_right) | set(true_down))


import numpy as np

def TraceSegment(
    pa, pb, map, min_dist=0.05, offset_dist=0.002,
    sample_fractions=(0.5,),
):
    """
    Traces the sequence of regions from pa to pb.
    Filters out regions if the segment only lies on the boundary.
    """
    intersections = []
    intersections.append({'p': pa, 't': 0.0})
    intersections.append({'p': pb, 't': 1.0})
    
    # 1. Find all intersections with map edges
    for edge in map.edges:
        # Parallel lines have no unique intersection point. Collinear overlap
        # is handled later by the two-sided midpoint interior test, so it must
        # not be passed to lineIntersect (whose denominator would be zero).
        if Graph.parallel(pa, pb, edge.tail.p, edge.head.p):
            continue
        if Graph.crossLines(pa, pb, edge.tail.p, edge.head.p):
            p_cross = Graph.lineIntersect(pa, pb, edge.tail.p, edge.head.p)
            
            if abs(pb.x - pa.x) > 1e-5:
                t = (p_cross.x - pa.x) / (pb.x - pa.x)
            else:
                t = (p_cross.y - pa.y) / (pb.y - pa.y)
            
            if 0.0001 < t < 0.9999:
                intersections.append({'p': p_cross, 't': t})

    # 2. Sort points chronologically
    intersections.sort(key=lambda x: x['t'])
    
    # 3. Remove duplicate points (vertex hits)
    unique_pts = [intersections[0]['p']]
    for i in range(1, len(intersections)):
        if Graph.pointDist(intersections[i]['p'], unique_pts[-1]) > 0.0001:
            unique_pts.append(intersections[i]['p'])

    path_sequence = []
    
    # 4. Calculate the perpendicular vector for offset checking
    dx = pb.x - pa.x
    dy = pb.y - pa.y
    length = np.sqrt(dx**2 + dy**2)
    
    if length > 1e-7:
        perp_x = (-dy / length) * offset_dist
        perp_y = (dx / length) * offset_dist
    else:
        perp_x, perp_y = 0, 0

    for i in range(len(unique_pts) - 1):
        p1 = unique_pts[i]
        p2 = unique_pts[i+1]
        
        if Graph.pointDist(p1, p2) < min_dist:
            continue
            
        for face in map.faces:
            if not face.bounded:
                continue
            visibly_inside = True
            for fraction in sample_fractions:
                sample = Graph.Vector(
                    p1.x + fraction * (p2.x - p1.x),
                    p1.y + fraction * (p2.y - p1.y),
                )
                p_left = Graph.Vector(sample.x + perp_x, sample.y + perp_y)
                p_right = Graph.Vector(sample.x - perp_x, sample.y - perp_y)
                if not (
                    Graph.pointInsideFace(p_left, face)
                    and Graph.pointInsideFace(p_right, face)
                ):
                    visibly_inside = False
                    break
            if visibly_inside:
                path_sequence.append(face)
                break 
                
    return path_sequence










#                       SHARED SUBROUTINES

def LetVerticesBeText(vertices,names,codes):
    text =""
    for i in range(len(vertices)):
        vName = identifyVertex(vertices[i],codes[i])
        if vName == "":
            return ""
        text += "Let " + names[i] + " be " + vName  + ". "
    return text


def identifyVertex(v,code):
    possIDs = vertexIdentifiers(v)
    if len(possIDs) == 0:
        return ""
    return decode(possIDs,code)

def vertexIdentifiers(v):
    if v.num < 4:
       return [frameCornerVertexID(v.num)]
    possIDs = []
    for face in v.faces:
        if face.bounded:
            possIDs += faceExtremeVertexID(v,face,True)
    return possIDs if possIDs else faceMeetingID(v)

def identifyVertexForQ11(v,face,code):
    if v.num < 4:
       return frameCornerVertexID(v.num)
    possIDs = faceExtremeVertexID(v,face,False)
    if not possIDs:
       possIDs = vertexFaceMeetForQ11(v,face)
    if len(possIDs) == 0:
        return ""
    return decode(possIDs,code)

def boundedMeetingFaces(v):
     """Return every bounded region incident to v, including collinear boundary splits."""
     return [face for face in v.faces if face.bounded]


def frameEdgeForVertex(v):
     """Return the frame side containing v, or None for an interior vertex."""
     outside = next((face for face in v.faces if not face.bounded), None)
     if outside is None:
          return None
     frame_vertices = outside.vertices
     min_x = min(va.p.x for va in frame_vertices)
     max_x = max(va.p.x for va in frame_vertices)
     min_y = min(va.p.y for va in frame_vertices)
     max_y = max(va.p.y for va in frame_vertices)
     if abs(v.p.x - min_x) < epsilon:
          return "left"
     if abs(v.p.x - max_x) < epsilon:
          return "right"
     if abs(v.p.y - min_y) < epsilon:
          return "bottom"
     if abs(v.p.y - max_y) < epsilon:
          return "top"
     return None


def meetingVertexText(v, faces):
     side = frameEdgeForVertex(v)
     regions = Faces2TextForVertexID(faces)
     if side is not None:
          return ("the vertex on the " + side +
                  " edge of the frame where regions " + regions + " meet")
     return ("the vertex not on the frame where regions " + regions +
             " meet and no other labeled region meets")


def faceMeetingID(v):
     ffl = boundedMeetingFaces(v)
     if len(ffl) < 2:
          return []
     fa = ffl[0]
     ff = set(ffl)
     text = meetingVertexText(v, ffl)
     # Use all boundary vertices, not only geometric corners. Otherwise a
     # collinear split point can make the same description ambiguous.
     for va in fa.vertices:
         if (va != v and ff == set(boundedMeetingFaces(va)) and
             frameEdgeForVertex(va) == frameEdgeForVertex(v)):
              return []
     return [text]

  

def vertexFaceMeetForQ11(v,face):
     if not face.bounded or v not in face.trueVertices:
          return []
     ffb = [f for f in boundedMeetingFaces(v) if f != face]
     if len(ffb) == 0:
          return []
     ff = set([face] + ffb)
     for va in face.vertices:
         if (va != v and ff == set(boundedMeetingFaces(va)) and
             frameEdgeForVertex(va) == frameEdgeForVertex(v)):
              return []
     return [meetingVertexText(v, [face] + ffb)]



def faceExtremeVertexID(v, face, angleOption):
    """
    Identifies if a vertex v is a geometric extreme (left/right/top/bottom/angle)
    within a specific face.
    """
    if v not in face.trueVertices:
        return []

    alternatives = [alt for alt in face.trueVertices if alt != v]
    
    if not alternatives:
        return []

    left, right = horizontallyDistinct(v, alternatives)
    bottom, top = verticallyDistinct(v, alternatives)
    
    acute, obtuse = False, False
    if angleOption:
        acute, obtuse = angleDistinct(v, face)

    texts = []

    if left:
        texts.append("the leftmost vertex of " + face.letter)
    elif right:
        texts.append("the rightmost vertex of " + face.letter)

    if bottom:
        texts.append("the bottommost vertex of " + face.letter)
    elif top:
        texts.append("the topmost vertex of " + face.letter)

    if acute:
        texts.append("the vertex of " + face.letter + " with the sharpest angle")
    elif obtuse:
        texts.append("the vertex of " + face.letter + " with the widest angle")

    if not texts:    
        return CornerText(v, face, alternatives)
    
    return texts

def horizontallyDistinct(v,alternatives):
    global extremeVertexGap
    left = True
    right = True
    for a in alternatives:
        if a.p.x < v.p.x + extremeVertexGap:
            left = False        
        if a.p.x > v.p.x - extremeVertexGap:
            right = False    
    return left,right

def verticallyDistinct(v,alternatives):
    bottom = True
    top = True
    for a in alternatives:
        if a.p.y < v.p.y + extremeVertexGap:
            bottom = False        
        if a.p.y > v.p.y - extremeVertexGap:
            top = False
    return bottom,top

def angleDistinct(v,face):
    if not face.bounded or not face.convex or v not in face.trueVertices:
        return False, False
    vang = Graph.angleAtFace(v,face)
    sharp = True
    obtuse = True 
    for va in face.trueVertices:
        if va == v:
            continue
        ang = Graph.angleAtFace(va,face)
        if ang < vang + np.pi/9:
            sharp = False
        if ang > vang - np.pi/9:
            obtuse = False
    return sharp, obtuse            


def frameCornerVertexID(n):
    str = "the vertex at the "
    match n:
       case 0:
          str += "bottom left "
       case 1: 
          str += "bottom right "
       case 2:
          str += "top right "
       case 3:
          str += "top left "
    return str + "of the overall diagram"

def CornerText(v,face,alternatives):
    bottomLeft=True
    bottomRight=True
    topLeft=True
    topRight=True
    for a in alternatives:
        if (a.p.x-v.p.x < -epsilon):
           bottomLeft, topLeft = False,False
        elif (v.p.x-a.p.x < -epsilon):
           bottomRight, topRight = False,False
        if (a.p.y-v.p.y < -epsilon):
           bottomLeft, bottomRight = False,False
        elif (v.p.y-a.p.y < -epsilon):
           topLeft, topRight = False,False
        if (a.p.x-v.p.x < smallDist and a.p.y-v.p.y < smallDist):
            bottomLeft=False
        if (v.p.x-a.p.x < smallDist and a.p.y-v.p.y < smallDist):
            bottomRight=False
        if (a.p.x-v.p.x < smallDist and v.p.y-a.p.y < smallDist):
            topLeft=False
        if (v.p.x-a.p.x < smallDist and v.p.y-a.p.y < smallDist):
            topRight=False
    if bottomLeft:
        return ["the bottom left vertex of " + face.letter]
    if bottomRight:
        return ["the bottom right vertex of " + face.letter]
    if topLeft:
        return ["the top left vertex of " + face.letter]
    if topRight:
        return ["the top right vertex of " + face.letter]
    return []

def identifyEdgeTexts(va,vb):
    texts = []
    for fa in va.faces:
        if va in fa.trueVertices and vb in fa.trueVertices:
            for i in range(len(fa.trueVertices)-1):
                if va == fa.trueVertices[i]:
                    if vb == fa.trueVertices[i+1]:
                        texts = texts + identifyEdgeFace(va,vb,fa)
                    elif vb == fa.trueVertices[i-1]:           
                        texts = texts + identifyEdgeFace(vb,va,fa)
    return texts

def identifyEdgeLabel(va, vb, map):
    """
    Returns a stable e-number for the undirected edge between va and vb.
    Reverse half-edges share the same label.
    """
    edge_keys = []
    for edge in map.edges:
        key = tuple(sorted([edge.tail.num, edge.head.num]))
        if key not in edge_keys:
            edge_keys.append(key)

    target_key = tuple(sorted([va.num, vb.num]))
    if target_key in edge_keys:
        return "e" + str(edge_keys.index(target_key) + 1)
    return "e1"

def identifyEdgeFace(va, vb, fa):
    # Combined description logic
    return idEdgeByBounds(va, vb, fa)

def idEdgeByBounds(va, vb, fa):
    """
    Identifies the edge of face 'fa' by checking what lies on the opposite side.
    Includes a strict check to ensure boundary descriptions are coordinate-accurate.
    """
    oppFaces = SingleEdgeOppFaces(va, vb, fa)
    if not oppFaces:
        return []
    
    maxX, maxY = 1.0, 1.0 
    
    on_left   = abs(va.p.x) < 1e-5 and abs(vb.p.x) < 1e-5
    on_right  = abs(va.p.x - maxX) < 1e-5 and abs(vb.p.x - maxX) < 1e-5
    on_bottom = abs(va.p.y) < 1e-5 and abs(vb.p.y) < 1e-5
    on_top    = abs(va.p.y - maxY) < 1e-5 and abs(vb.p.y - maxY) < 1e-5
    
    is_on_frame = on_left or on_right or on_bottom or on_top

    if not oppFaces[0].bounded:
        if is_on_frame:
            oppText = "the outside of the frame"
        else:
            return [] 
            
    elif len(oppFaces) == 1:
        oppText = f"region {oppFaces[0].letter}"
        
    else:
        letters = [f.letter for f in oppFaces]
        oppText = "regions " + ", ".join(letters[:-1]) + ", and " + letters[-1]
    
    return [f"the edge of {fa.letter} that meets {oppText}"]

def SingleEdgeOppFaces(va, vb, f):
    """
    Finds faces on the opposite side of the segment defined by va and vb.
    """
    oppFaces = []
    
    try:
        indexA = f.vertices.index(va)
        indexB = f.vertices.index(vb)
    except ValueError:
        return []

    ee = f.edges
    n = len(ee)
    
    if indexA < indexB:
        edgesIn = f.edges[indexA:indexB]
        edgesOut = f.edges[indexB:n] + f.edges[0:indexA]
    else:
        edgesIn = f.edges[indexA:n] + f.edges[0:indexB]
        edgesOut = f.edges[indexB:indexA]
        
    for e in edgesIn:
        oppFace = e.reverse.leftFace
        if oppFace not in oppFaces:
            oppFaces.append(oppFace)
            
    for e in edgesOut:
        if e.reverse.leftFace in oppFaces:
            return []
            
    return oppFaces

def idExtremeEdge(va,vb,fa):
    global smallDist
    tilt = np.pi/6
    dir = Graph.PointDirection(va.p,vb.p)
    if (dir < tilt) or (np.pi - tilt < dir < np.pi+tilt) or (2*np.pi -tilt < dir):
        return idHorizontalEdge(va,vb,fa)
    elif (np.pi/2 - tilt < dir < np.pi/2+tilt) or (3*np.pi/2 - tilt < dir < 3*np.pi/2+tilt):
        return idVerticalEdge(va,vb,fa)
    else:
        return []

def idVerticalEdge(va,vb,fa):
    global smallDist
    minX = True
    maxX = True
    leftAB = max(va.p.x,vb.p.x) + smallDist
    rightAB = min(va.p.x,vb.p.x) - smallDist
    for v in fa.vertices:
        if v != va and v != vb:
            if v.p.x < leftAB:
                minX = False
            if v.p.x > rightAB:
                maxX = False
    if minX:
        return ["the leftmost edge of " + fa.letter]
    elif maxX:
        return ["the rightmost edge of " + fa.letter]
    else:
        return []
    

def idHorizontalEdge(va,vb,fa):
    global smallDist
    minY = True
    maxY = True
    botAB = max(va.p.y,vb.p.y) + smallDist
    topAB = min(va.p.y,vb.p.y) -smallDist
    for v in fa.vertices:
        if v != va and v != vb:
            if v.p.y < botAB:
                minY = False
            if v.p.y > topAB:
                maxY = False
    if minY:
        return ["the bottom edge of " + fa.letter]
    elif maxY:
        return ["the top edge of " + fa.letter]
    else:
        return []


  
def Faces2TextForVertexID(faces):    
    outside = False
    properFaces = []
    for i in range(len(faces)):
        if faces[i].bounded:
            properFaces += [faces[i]]
        else:
            outside = True
    text = properFaces[0].letter
    if len(properFaces) == 2:
        text += " and " +  properFaces[1].letter
    elif len(properFaces) > 2:
        for i in range(1,len(properFaces)-1):
            text += ", " + properFaces[i].letter
        text += ", and " + properFaces[-1].letter
    if outside:
        text += " with the outside of the frame"
    return text
    

     
def Faces2Text(faces):
    if len(faces) == 0:
        return "None"
    is_set = isinstance(faces, set)
    ordered_faces = sorted(faces, key=lambda face: face.letter) if is_set else faces
    if is_set:
        faceText = "{"
    else:
        faceText = "["
    first = True
    for face in ordered_faces:
         if first:
             first = False
         else:
           faceText += ", "
         faceText += face.letter
    if is_set:
        return faceText+"}" 
    else:
        return faceText + "]"

def FacePairCollection2Text(fps):
    if len(fps) == 0:
        return "None"
    first = True
    is_set = isinstance(fps, set)
    ordered_pairs = (
        sorted(
            fps,
            key=lambda pair: tuple(sorted((pair[0].letter, pair[1].letter))),
        )
        if is_set else fps
    )
    if is_set:
        text = "{"
    else:
        text = "["   
    for fp in ordered_pairs:
         fa,fb = fp
         if first:
            first = False
         else:    
             text += ", "             
         text +=  FacePair2Text(fa,fb)
    if is_set:
        text += "}"
    else:
        text += "]" 
    return text 
 


def FacePair2Text(fa,fb):
    first, second = sorted((fa.letter, fb.letter))
    return "(" + first + ", " + second + ")" 

def disjointLists(la,lb):
    disjoint = True
    for x in la:
        if x in lb:
            return False
    return True

# As far as I can tell, Pythons library routines for doing this generally are absurdly awkward
def order3(m,a,b):   
    if m[0] < m[1]:
        if m[1] < m[2]:
            i,j,k = 0,1,2
        elif m[0] < m[2]:
            i,j,k = 0,2,1 
        else: 
            i,j,k = 2,0,1  
    else:   
        if m[0] < m[2]:
            i,j,k = 1,0,2
        elif m[1] < m[2]:
            i,j,k = 1,2,0
        else: 
            i,j,k = 2,1,0           
    return [m[i],m[j],m[k]], [a[i],a[j],a[k]], [b[i],b[j],b[k]]    

def parallelSort(values,ll):
    for i in range(1,len(values)):
        j = i
        while j > 0 and values[j] < values[j-1]:
           values[j-1],values[j] = values[j],values[j-1]
           ll[j-1],ll[j] = ll[j],ll[j-1]
           j -= 1

    return values, ll

def decode(l,code):
    return l[code%len(l)]
          

def FaceUnion(f1, f2=None, *extra):
    if isinstance(f1, (list, tuple)) or extra:
        import map_helpers
        regions = list(f1) if isinstance(f1, (list, tuple)) else [f1, f2, *extra]
        try:
            return map_helpers.merge(*regions)
        except ValueError:
            return False
    if f2 is None or f1 is f2:
        return False
    [found,start,stop] = consecCommonEdges(f1,f2)
    if not found:
        return False
    va,vb = start.tail, stop.head
    vv1, ee1 = VerticesBetween(vb,va,f1)
    vv2, ee2 = VerticesBetween(va,vb,f2)
    pf = PseudoFace(vv1+vv2+[vv1[0]],ee1+ee2)
    pf.area = f1.area + f2.area
    return pf

def consecCommonEdges(f1,f2):
    n = len(f1.edges)
    stop = -1
    start = -1
    if f1.edges[0].reverse in f2.edges:        
        for i in range(1,n):
            if f1.edges[i].reverse in f2.edges:
                if start != -1:
                    return [False,False,False]
                if stop != -1:
                    start = i
            else:
               if stop == -1:    
                   stop = i-1
        if start == -1:
            start = 0
    else:
        for i in range(1,n):
            if f1.edges[i].reverse in f2.edges:           
                if stop != -1:
                    return [False,False,False]
                if start == -1:
                    start = i
            else:
                if start != -1 and stop == -1:
                    stop = i-1
        if stop == -1:
            stop = n-1
    if start != -1 and stop != -1:
        return True, f1.edges[start], f1.edges[stop]
    else:
        return False, False, False

def VerticesBetween(va,vb,f):
    n = len(f.edges)
    b = f.vertices.index(va)
    t = f.vertices.index(vb)
    if b < t:
        return f.vertices[b:t], f.edges[b:t]
    else:
        return f.vertices[b:n]+f.vertices[0:t], f.edges[b:n]+f.edges[0:t]

def UnionText(fa,fb,uname):
    return UnionTextMany([fa, fb], uname)


def UnionTextMany(regions, uname="U"):
    return "Let " + uname + " be the union of regions " + JoinNames([face.letter for face in regions]) + ". "

def ShowPseudoFace(f):
    print("Vertices:")
    for v in f.vertices:
        print(str(v))
    print("Edges")
    for e in f.edges:
        print(str(e))
    print("Bounded", f.bounded)
    if (f.bounded):  
        print("Convex", f.convex, "Area", f.area)
        trueText = "True Vertices: "
        for v in f.trueVertices:
            trueText += str(v) + ", "
        print(trueText)


def FacesCrossedInOrder(pa,pb,faces):
    currentFace = False
    fine = int(100*(abs(pb.x-pa.x) + abs(pb.y-pa.y)))
    crossedFaces =  []
    for i in range(fine+1):
        t = i/fine
        px = (1-t)*pa.x + t*pb.x
        py = (1-t)*pa.y + t*pb.y
        if (currentFace != False and
               Graph.pointInsideFace(Graph.Vector(px,py),currentFace)):
            continue
        for face in faces:
            if (face != currentFace and 
                 Graph.pointInsideFace(Graph.Vector(px,py),face)):
                currentFace = face
                crossedFaces += [face]
    return crossedFaces
     
def LineCrossesFaces(pa, pb, visibleSeg, map, min_dist=0.0005):
    """
    Checks which faces the line segment pa-pb crosses.
    min_dist: The minimum length the segment must travel inside a face 
              to be counted.
    """
    global epsilon, smallAng, angleeps
    
    dist_ab = Graph.vecDist(pa, pb)
    if dist_ab < epsilon: 
        return [], -1
    
    angles_a = {}
    angles_b = {}
    coincident_vertices = set()
    
    for v in map.vertices:
        if Graph.vecDist(v.p, pa) < epsilon or Graph.vecDist(v.p, pb) < epsilon:
            coincident_vertices.add(v)
        else:
            angles_a[v.num] = Graph.signedAngle(pb, pa, v.p)
            angles_b[v.num] = Graph.signedAngle(pa, pb, v.p)

    crossed_faces = []
    min_quality = 100
    
    for face in map.faces[1:]:
        extreme_left = -100
        extreme_right = 100
        valid_face = False

        for i in range(len(face.vertices) - 1):
            v1 = face.vertices[i]
            v2 = face.vertices[i+1]
            
            ang_a1 = angles_a.get(v1.num, 100)
            ang_b1 = angles_b.get(v1.num, 100)
            
            if v1 in coincident_vertices or abs(ang_a1) < angleeps:
                 continue
            
            d_val = max(ang_a1, -ang_b1) if ang_a1 > 0 else min(ang_a1, -ang_b1)
            extreme_left = max(extreme_left, np.sin(d_val))
            extreme_right = min(extreme_right, np.sin(d_val))
            
            if v2 in coincident_vertices:
                is_left, is_right = OnePointDefSide(ang_a1, ang_b1)
            else:
                ang_a2 = angles_a.get(v2.num, 100)
                ang_b2 = angles_b.get(v2.num, 100)
                is_left, is_right = TwoPointDefSide(ang_a1, ang_a2, ang_b1, ang_b2, visibleSeg)          
            
            if is_left:
                extreme_left = max(extreme_left, smallAng * 1.1)
            if is_right:
                extreme_right = min(extreme_right, -smallAng * 1.1)
            
            valid_face = True

        if not valid_face:
            continue

        if -smallAng < extreme_left < smallAng or -smallAng < extreme_right < smallAng:
           return [], -1
        
        if extreme_left > smallAng and extreme_right < -smallAng:
            actual_path_len = CalculateIntersectionLength(pa, pb, face)
            
            if actual_path_len > min_dist:
                crossed_faces.append(face) 
                min_quality = min(min_quality, abs(extreme_left), abs(extreme_right))
            
    return crossed_faces, min_quality

def CalculateIntersectionLength(pa, pb, face):
    """ Helper to find the total length of segment pa-pb inside a given face """
    pts = [pa, pb]
    for edge in face.edges:
        if Graph.crossLines(pa, pb, edge.tail.p, edge.head.p):
            p_cross = Graph.lineIntersect(pa, pb, edge.tail.p, edge.head.p)
            pts.append(p_cross)
    
    if abs(pb.x - pa.x) > 0.0001:
        pts.sort(key=lambda p: p.x if pb.x > pa.x else -p.x)
    else:
        pts.sort(key=lambda p: p.y if pb.y > pa.y else -p.y)
        
    total_len = 0
    for i in range(len(pts) - 1):
        mid = Graph.midpoint(pts[i], pts[i+1])
        if Graph.pointInsideFace(mid, face):
            total_len += Graph.vecDist(pts[i], pts[i+1])
    return total_len

def TwoPointDefSide(aj, ak, bj, bk, visibleSeg):
    # Logic for determining which side of the line a segment lies on
    left = visibleSeg and ((aj > np.pi/2 and bj > -np.pi/2) or (aj < np.pi/2 and bj < -np.pi/2))
    left = left or (aj > np.pi/2 and ak < np.pi/2) or (aj < np.pi/2 and ak > np.pi/2)
    left = left or (bj > -np.pi/2 and bk < -np.pi/2) or (bj < -np.pi/2 and bk > -np.pi/2)
    
    right = visibleSeg and ((aj > -np.pi/2 and bj > np.pi/2) or (aj < -np.pi/2 and bj < np.pi/2))
    right = right or (bj > np.pi/2 and bk < np.pi/2) or (bj < np.pi/2 and bk > np.pi/2)
    right = right or (aj > -np.pi/2 and ak < -np.pi/2) or (aj < -np.pi/2 and ak > -np.pi/2)
    return left, right

def OnePointDefSide(aj, bj):
    left =  (aj > np.pi/2 and bj > -np.pi/2) or (aj < np.pi/2 and bj < -np.pi/2)
    right = (aj > -np.pi/2 and bj > np.pi/2) or (aj < -np.pi/2 and bj < np.pi/2)
    return left, right

def TwoPointDefSide(aj,ak,bj,bk,visibleSeg):
    left = visibleSeg and ((aj > np.pi/2 and bj > -np.pi/2) or (aj < np.pi/2 and bj < -np.pi/2))
    left = left or (aj > np.pi/2 and ak < np.pi/2) or (aj < np.pi/2 and ak > np.pi/2)
    left = left or (bj > -np.pi/2 and bk < -np.pi/2) or (bj < -np.pi/2 and bk > -np.pi/2)
    right = visibleSeg and ((aj > -np.pi/2 and bj > np.pi/2) or (aj < -np.pi/2 and bj < np.pi/2))
    right = right or (bj > np.pi/2 and bk < np.pi/2) or (bj < np.pi/2 and bk > np.pi/2)
    right = right or (aj > -np.pi/2 and ak < -np.pi/2) or (aj < -np.pi/2 and ak > -np.pi/2)
    return left, right



def LineCrossesFacesOld(pa,pb,map):
    global smallDist, epsilon
    n = Graph.UnitNormal(pa,pb)
    dotProds = []
    for v in map.vertices:
        dotProds  += [Q22DotProd(v.p,pa,n)]
    interiorFaces = []
    worstQuality = 100
    for f in map.faces:
        if f.bounded:
            bigPos = -epsilon
            bigNeg = -epsilon
            smallPos = 100
            smallNeg = 100
            coin = 0
            for v in f.vertices[1:]:
                d = dotProds[v.num]
                if d > epsilon:
                    bigPos = max(bigPos,d)
                    smallPos = min(smallPos,d)
                if -d > epsilon:
                    bigNeg = max(bigNeg,-d)
                    smallNeg = min(smallNeg,-d)
                if abs(dotProds[v.num]) < epsilon:
                    coin += 1
            quality, crosses = qualityCross(pa,pb,f,bigPos,smallPos,bigNeg,smallNeg,coin)
            if quality < 0:            
                return [], -1
            if crosses:
                interiorFaces += [f]            
            worstQuality = min(worstQuality,quality)
    return interiorFaces, worstQuality*(len(interiorFaces)+1) 

def distinct(l):
   for i in range(len(l)-1):
       for j in range(i+1,len(l)):
           if l[i]==l[j]:
               return False
   return True

def qualityCross(pa,pb,f,bigPos,smallPos,bigNeg,smallNeg,coin):
    global smallDist
    offset = smallDist
    if coin > 0:
        offset = 0.01
    if bigPos > offset and bigNeg > offset:
       return min(bigPos,bigNeg), True
    if coin >= 2:
       return 100, False
    if smallNeg == 100:
        quality = smallPos
        if obviouslyOneSide(f,pa,pb):
            return 0.5, False
    elif smallPos == 100:
        quality = smallNeg
        if obviouslyOneSide(f,pa,pb):
            return 0.5, False
    else: 
        quality = -1
    if quality < offset:
        quality = -1
    return quality, False

def obviouslyOneSide(f,pa,pb):
    for v in f.vertices[1:]:
        if obviouslyVertexOneSide(v.p,pa,pb):
            return True
    for e in f.edges:
        if (obviouslyVertexOneSide(pa,e.tail.p,e.head.p) or
            obviouslyVertexOneSide(pb,e.tail.p,e.head.p)):
             return True
    return False


def obviouslyVertexOneSide(px,pa,pb):
    vp = Graph.vecProject(px,pa,pb)
    return Graph.lineBetween(vp,pa,pb) and Graph.vecDist(px,vp) < 0.2


def SharesVertex(f,faces):
    for v in f.vertices[1:]:
        for ff in faces:
            if ff in v.faces:
                return True
    return False


# Vertex-property taxonomy preview additions (legacy Question1..34 unchanged).
import math as _vp_math
import random as _vp_random
from itertools import combinations as _vp_combinations
import map_helpers as _vp_helpers
from vertex_semantics import VERTEX_DEFINITION as _vp_definition, VERTEX_ONLY_CONTACT_DEFINITION as _vp_contact_definition, VERTEX_COUNT_TYPES as _vp_count_types, POINT_CONTACT_TYPES as _vp_contact_types

VERTEX_PROPERTY_CONDITION_IDS = ("C-009", "C-031", "C-032", "C-090", "C-091", "C-093", "C-094", "C-095", "C-097", "C-098", "C-099", "C-100", "C-101", "C-102")

def _vp_vertices(f): return list(dict.fromkeys(f.vertices))
def _vp_corners(f):
    """Region vertices are boundary turns; boundary incidence stays separate."""
    return list(dict.fromkeys(f.trueVertices))
def _vp_position(v): return (float(v.p.x),float(v.p.y))
def _vp_on_frame(v): return min(abs(v.p.x),abs(v.p.y),abs(v.p.x-1),abs(v.p.y-1)) < 1e-8
def _vp_labels(fs): return sorted(f.letter for f in fs)
def _vp_names(fs): return ', '.join(_vp_labels(fs)) or 'None'
def _vp_neighbors(f,fs):
    # Oracle 1: half-edge adjacency and vertex incidence.
    result = set(_vp_helpers.vertex_only_neighbors(f))
    # Oracle 2: common points, excluding any positive-length common boundary.
    geometric = {g for g in fs if g is not f and set(_vp_vertices(f)) & set(_vp_vertices(g))
                 and not any(e.reverse.leftFace is g for e in f.edges)}
    assert result == geometric
    return result


def _vp_describe(v):
    # Native descriptions are generated only when unambiguous under existing guards.
    text = identifyVertex(v,0)
    return text if text else ''


def _vp_crossing_independent(f,a,b):
    """Cut a line into boundary-intersection intervals and test interval midpoints."""
    ax,ay=_vp_position(a); bx,by=_vp_position(b); dx,dy=bx-ax,by-ay
    ts=[]
    for e in f.edges:
        x,y=_vp_position(e.tail); u,v=_vp_position(e.head); ex,ey=u-x,v-y
        den=dx*ey-dy*ex
        if abs(den)<1e-10: continue
        t=((x-ax)*ey-(y-ay)*ex)/den
        s=((x-ax)*dy-(y-ay)*dx)/den
        if -1e-9 <= s <= 1+1e-9: ts.append(t)
    def inside(x,y):
        hit=False
        for e in f.edges:
            x1,y1=_vp_position(e.tail);x2,y2=_vp_position(e.head)
            if abs((x-x1)*(y2-y1)-(y-y1)*(x2-x1))<1e-9 and min(x1,x2)-1e-9<=x<=max(x1,x2)+1e-9 and min(y1,y2)-1e-9<=y<=max(y1,y2)+1e-9:
                return False
            if (y1>y)!=(y2>y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: hit=not hit
        return hit
    ts=sorted(set(round(t,10) for t in ts))
    return any(v-u>1e-7 and inside(ax+(u+v)/2*dx,ay+(u+v)/2*dy) for u,v in zip(ts,ts[1:]))


def VertexOnlyBoundaryOrder(face, start, go_counterclockwise=True):
    """Order vertex-only neighbors by boundary position AND exterior fan.

    Native face boundaries are counterclockwise. At a contact vertex, sweep
    the exterior sectors from the incoming edge's reverse ray to the outgoing
    ray, counterclockwise for a CCW walk (and in reverse for a CW walk).
    Candidates at the starting vertex are processed first, treating the closing
    edge as the incoming edge. Prefer a non-contact start in generated questions.

    Returns region objects, contact records, and ordered per-vertex groups.
    Outside and all edge-sharing neighbors are excluded. Region names never
    determine the order.
    """
    boundary=_vp_vertices(face)
    if start not in boundary:
        raise ValueError('Start must be a boundary vertex of the target region.')
    signed=sum(e.tail.p.x*e.head.p.y-e.head.p.x*e.tail.p.y for e in face.edges)
    if signed<=0:
        raise ValueError('Expected the native counterclockwise face boundary.')
    candidates=set(_vp_helpers.vertex_only_neighbors(face))
    contacts={g:set(boundary)&set(_vp_vertices(g)) for g in candidates}
    if any(len(points)!=1 for points in contacts.values()):
        raise ValueError('Each candidate must have exactly one contact point.')
    index=boundary.index(start)
    step=1 if go_counterclockwise else -1
    walk=[boundary[(index+step*i)%len(boundary)] for i in range(len(boundary))]
    ordered,records,groups=[],[],[]
    for boundary_index,vertex in enumerate(walk):
        local={g for g,points in contacts.items() if vertex in points}
        if not local:
            continue
        incoming=[e for e in face.edges if e.head is vertex]
        outgoing=[e for e in face.edges if e.tail is vertex]
        if len(incoming)!=1 or len(outgoing)!=1:
            raise ValueError('Target boundary must be simple at every vertex.')
        arcs=sorted(vertex.outarcs,key=lambda e:_vp_math.atan2(e.head.p.y-vertex.p.y,e.head.p.x-vertex.p.x))
        cursor=arcs.index(incoming[0].reverse)
        stop=arcs.index(outgoing[0])
        exterior=[]
        for _ in range(len(arcs)):
            if cursor==stop:
                break
            sector=arcs[cursor].leftFace
            if sector is face:
                raise ValueError('Exterior sweep unexpectedly entered the target region.')
            exterior.append(sector)
            cursor=(cursor+1)%len(arcs)
        else:
            raise ValueError('Exterior sweep did not reach the outgoing edge.')
        if not go_counterclockwise:
            exterior.reverse()
        local_order=[g for g in exterior if g in local]
        if len(local_order)!=len(local) or set(local_order)!=local:
            raise ValueError('Contact sectors do not give a unique candidate order.')
        ordered.extend(local_order)
        for g in local_order:
            records.append({'region':g.letter,'point':_vp_position(vertex),
                            'boundary_index':boundary_index,'exterior_fan_index':exterior.index(g)})
        groups.append({'point':_vp_position(vertex),'boundary_index':boundary_index,
                       'regions':[g.letter for g in local_order],
                       'exterior_sector_order':[g.letter for g in exterior]})
    if len(ordered)!=len(candidates) or set(ordered)!=candidates:
        raise ValueError('Boundary walk did not visit every candidate exactly once.')
    return ordered,records,groups


def _vp_distance_comparison_ratios(distance_pairs, minimum_ratio=MIN_REFERENCE_DISTANCE_RATIO):
    """Farther/nearer distance ratio per vertex; reject zeros and near-ties.

    There is deliberately no upper ratio bound or absolute-distance margin.
    """
    ratios=[]
    for first,second in distance_pairs:
        nearer,farther=sorted((first,second))
        if nearer<=0:return None
        ratio=farther/nearer
        if ratio<minimum_ratio:return None
        ratios.append(ratio)
    return ratios


def VertexPropertyCandidates(m, provenance, condition_ids=None, union_sizes=(2,3)):
    """Yield bounded candidates for new taxonomy C IDs on an EXISTING native map.

    Does not generate or alter maps. Returns dictionaries containing question,
    answer, local complexity, provenance and independently checkable evidence.
    Legacy Q10/Q20 remain in RandomQuestions; the baseline Q-ID registry is unchanged.
    """
    requested=set(VERTEX_PROPERTY_CONDITION_IDS if condition_ids is None else condition_ids)
    fs=[f for f in m.faces if f.bounded];_vp_helpers.use_map(m)
    ns={f:_vp_neighbors(f,fs) for f in fs}
    desc={v:_vp_describe(v) for v in m.vertices}
    def emit(cid,n,q,a,evidence,**extra):
        if cid in _vp_count_types:q+=' '+_vp_definition
        if cid in _vp_contact_types:q+=' '+_vp_contact_definition
        return dict(condition_id=cid,complexity=int(n),question=q,answer=a,
                    evidence=evidence,provenance=provenance,**extra)
    for f in fs:
        nv=len(ns[f])
        if "C-009" in requested and 3<=nv<=6:
            yield emit('C-009',nv,f'Which regions touch region {f.letter} only at a vertex? A region that shares an edge with {f.letter} does not count. Enter “None” if there are none.',_vp_names(ns[f]),{'target_region':f.letter,'vertex_only_neighbors':_vp_labels(ns[f])})
        # Frame counts: independent coordinates versus outside adjacency.
        frame={v for v in _vp_corners(f) if _vp_on_frame(v)}
        via_edges={v for v in _vp_corners(f) if any(not g.bounded for g in v.faces)}
        assert frame==via_edges
        starts=[v for v in _vp_vertices(f) if desc[v]]
        contacts={g:set(_vp_vertices(f))&set(_vp_vertices(g)) for g in ns[f]}
        if "C-098" in requested and 1<=nv<=6 and starts and all(len(vs)==1 for vs in contacts.values()):
            # A non-contact start avoids cutting an angular encounter group
            # at the cycle origin. If unavailable, the explicit start-first rule applies.
            non_contact=[v for v in starts if not any(v in points for points in contacts.values())]
            start=(non_contact or starts)[0]
            try:ordered,records,groups=VertexOnlyBoundaryOrder(f,start,True)
            except ValueError:continue
            angular_rule=f' At a shared contact vertex, follow the exterior regions counterclockwise from the arrival side of {f.letter}’s boundary to the departure side.'
            if any(start in points for points in contacts.values()):
                angular_rule+=' List candidates at v₁ first, using the closing boundary edge as the arrival side.'
            yield emit('C-098',nv,f'Let v₁ be {desc[start]}. Starting at v₁, trace the boundary of region {f.letter} counterclockwise until you return to v₁. List, in order, the regions that touch {f.letter} only at a single vertex, sharing no edge with it.'+angular_rule+' Only include labeled regions inside the frame. Do not include Outside. Enter “None” if there are none.',', '.join(g.letter for g in ordered),{'target_region':f.letter,'ordered_contacts':records,'ordered_vertex_groups':groups,'direction':'counterclockwise','start_vertex':_vp_position(start),'same_vertex_order':'exterior angular sweep from arrival side to departure side; no ties','start_vertex_handling':'starting-vertex candidates first, using the closing edge as the arrival side'})
        for e in (f.edges if "C-099" in requested else ()):
            if not ns[f]:continue
            g=e.reverse.leftFace
            if not g.bounded:continue
            # The shared geometric edge must be uniquely identifiable by its regions.
            if sum(x.reverse.leftFace is g for x in f.edges)!=1:continue
            crossed={h for h in fs if _vp_crossing_independent(h,e.tail,e.head)}
            if len(crossed)<2:continue
            tool_crossed=set(_vp_helpers.regions_crossed(_vp_helpers.extend(e.tail,e.head)))
            if crossed!=tool_crossed:continue
            # Generation constraints, not a change to the definition of crossing.
            # The defining edge necessarily lies on L1: only candidate neighbors
            # and genuinely crossed regions are screened for ambiguous contacts.
            assessed = crossed | ns[f]
            crossing_quality = {
                h.letter: assess_line_polygon(
                    [_vp_position(v) for v in _vp_vertices(h)],
                    _vp_position(e.tail), _vp_position(e.head))
                for h in assessed
            }
            if any(not q['acceptable'] for q in crossing_quality.values()):
                continue
            crossing_areas = assess_crossed_regions(
                {h.letter:[_vp_position(v) for v in _vp_vertices(h)] for h in crossed},
                _vp_position(e.tail),_vp_position(e.head),m.bounds[0]*m.bounds[1])
            if not crossing_areas['acceptable']:
                continue
            hits=crossed & ns[f]
            if len(hits)<=4:
                yield emit('C-099',len(hits),f'Let e₁ be the edge of {f.letter} that meets region {g.letter}. Extend e₁ in both directions to form straight line L1. Which of the regions that touch region {f.letter} only at a vertex does L1 pass through? Do not include a region if the line only coincides with its boundary without entering its interior. Enter “None” if there are none.',_vp_names(hits),{'target_region':f.letter,'all_line_crossed_regions':_vp_labels(crossed),'all_vertex_only_neighbors':_vp_labels(ns[f]),'intersection':_vp_labels(hits),'line_endpoints':[_vp_position(e.tail),_vp_position(e.head)],'minimum_line_crossed_regions':2,'minimum_vertex_only_neighbors':1,'empty_intersection_allowed':True,'line_crossing_constraints':{'minimum_smaller_area_fraction':DEFAULT_MIN_SMALLER_AREA_FRACTION,'reject_candidate_boundary_overlap':True,'reject_candidate_point_only_touch':True,'checked_regions':crossing_quality,'crossing_area_checks':crossing_areas}})
        for n in ((3,4,5,6,7) if "C-091" in requested else ()):
            if len(_vp_corners(f))!=n+2:continue
            vs=_vp_corners(f); top=max(vs,key=lambda v:v.p.y);bottom=min(vs,key=lambda v:v.p.y)
            if sum(abs(v.p.y-top.p.y)<.02 for v in vs)!=1 or sum(abs(v.p.y-bottom.p.y)<.02 for v in vs)!=1:continue
            i,j=vs.index(top),vs.index(bottom);ccw=(j-i)%len(vs)-1;cw=n-ccw
            if min(ccw,cw)<1 or ccw==cw:continue
            assert cw+ccw==len(vs)-2
            yield emit('C-091',n,f'Let v₁ be the topmost vertex of region {f.letter} and v₂ its bottommost vertex. Do you pass through more vertices of {f.letter} when traveling clockwise or counterclockwise along its boundary from v₁ to v₂? Do not count v₁ or v₂.', 'Clockwise' if cw>ccw else 'Counterclockwise',{'clockwise_intermediate':cw,'counterclockwise_intermediate':ccw,'region_vertex_count':len(vs)})
    # Bound the combinations; examples are previews rather than exhaustive data generation.
    available=[v for v in m.vertices if desc[v]]
    rng=_vp_random.Random(provenance['seed']);rng.shuffle(available)
    for vs in (list(_vp_combinations(available[:12],3))[:80] if requested & {"C-032","C-090"} else ()):
        for a,b in _vp_combinations(vs,2):
            # Top/bottom frame points make a height comparison decidable from
            # frame-position descriptions alone. Side-frame points remain valid.
            height=m.bounds[1]
            on_horizontal_frame=any(min(abs(v.p.y),abs(v.p.y-height))<epsilon for v in (a,b))
            if "C-032" in requested and not on_horizontal_frame and abs(a.p.y-b.p.y)>=.08*height:
                yield emit('C-032',2,f'Let v₁ be {desc[a]}. Let v₂ be {desc[b]}. Is v₁ higher than v₂?', 'Yes' if a.p.y>b.p.y else 'No',{'y_v1':a.p.y,'y_v2':b.p.y,'minimum_vertical_gap_fraction':0.08,'actual_vertical_gap_fraction':float(abs(a.p.y-b.p.y)/height),'frame_position_shortcut_excluded':True})
        a,b=vs[:2]
        for f in (fs if "C-090" in requested else ()):
            nv=len(_vp_corners(f))
            if not 3<=nv<=6:continue
            distances=[(_vp_math.dist(_vp_position(v),_vp_position(a)),_vp_math.dist(_vp_position(v),_vp_position(b))) for v in _vp_corners(f)]
            ratios=_vp_distance_comparison_ratios(distances)
            if ratios is None:continue
            delta=[first-second for first,second in distances]
            count=sum(x<0 for x in delta)
            # Independent algebraic squared-distance difference has the same sign.
            assert count==sum((v.p.x-a.p.x)**2+(v.p.y-a.p.y)**2 < (v.p.x-b.p.x)**2+(v.p.y-b.p.y)**2 for v in _vp_corners(f))
            yield emit('C-090',nv,f'Let v₁ be {desc[a]} and v₂ be {desc[b]}. How many vertices of region {f.letter} are closer to v₁ than to v₂?',str(count),{'region':f.letter,'reference_vertices':[_vp_position(a),_vp_position(b)],'target_vertices':[_vp_position(v) for v in _vp_corners(f)],'distance_pairs':distances,'farther_nearer_ratios':ratios,'minimum_distance_ratio':MIN_REFERENCE_DISTANCE_RATIO,'maximum_distance_ratio':None,'distance_differences':delta,'input_vertex_count':nv})
    for a,b in (_vp_combinations(fs,2) if requested & {"C-095","C-102"} else ()):
        fa=sum(_vp_on_frame(v) for v in _vp_corners(a));fb=sum(_vp_on_frame(v) for v in _vp_corners(b))
        if "C-095" in requested and 2<=fa+fb<=8:
            yield emit('C-095',fa+fb,f'Do region {a.letter} and region {b.letter} have the same number of vertices on the frame?', 'Yes' if fa==fb else 'No',{'frame_vertex_counts':{a.letter:fa,b.letter:fb}})
        na,nb=ns[a]-{b},ns[b]-{a}
        common_neighbors={g for g in fs if g not in (a,b) and set(_vp_vertices(g)) & set(_vp_vertices(a)) and set(_vp_vertices(g)) & set(_vp_vertices(b))} if "C-102" in requested else set()
        if "C-102" in requested and common_neighbors and na and nb and 2<=len(na)+len(nb)<=6 and all(len(set(_vp_vertices(f)) & set(_vp_vertices(g)))==1 for f,others in [(a,na),(b,nb)] for g in others):
            yield emit('C-102',len(na)+len(nb),f'Ignoring regions {a.letter} and {b.letter} themselves, do regions {a.letter} and {b.letter} touch exactly the same set of regions only at a single point, sharing no edge?', 'Yes' if na==nb else 'No',{'neighbor_sets':{a.letter:_vp_labels(na),b.letter:_vp_labels(nb)},'common_general_neighbors':_vp_labels(common_neighbors),'minimum_common_general_neighbors':1,'common_neighbor_contact_rule':'shared edge or vertex; labeled regions only, excluding the two compared regions'})
    for group in (_vp_combinations(fs,3) if "C-093" in requested else ()):
        counts=[sum(_vp_on_frame(v) for v in _vp_corners(f)) for f in group];n=sum(counts)
        if len(set(counts))==3 and 3<=n<=9:
            yield emit('C-093',n,'Order regions '+', '.join(f.letter for f in group)+' from fewest to most vertices lying on the frame.',', '.join(group[i].letter for i in sorted(range(3),key=lambda i:counts[i])),{'frame_vertex_counts':{f.letter:c for f,c in zip(group,counts)}})
    for f in (fs if "C-097" in requested else ()):
        contacts={g:set(_vp_vertices(f))&set(_vp_vertices(g)) for g in ns[f]}
        if 2<=len(contacts)<=6 and all(len(vs)==1 for vs in contacts.values()):
            for ref in available:
                values={g:_vp_math.dist(_vp_position(ref),_vp_position(next(iter(vs)))) for g,vs in contacts.items()}
                ordered=sorted(values,key=values.get)
                ratios=_vp_distance_comparison_ratios([(values[ordered[0]],values[ordered[1]])])
                if ratios is None:continue
                yield emit('C-097',len(contacts),f'Let v₁ be {desc[ref]}. Among the regions that touch region {f.letter} only at a vertex, which one touches {f.letter} at the point closest to v₁?',ordered[0].letter,{'target_region':f.letter,'reference_vertex':_vp_position(ref),'contact_points':{g.letter:_vp_position(next(iter(vs))) for g,vs in contacts.items()},'contact_distances':{g.letter:d for g,d in values.items()},'second_nearest_over_nearest_ratio':ratios[0],'minimum_distance_ratio':MIN_REFERENCE_DISTANCE_RATIO,'maximum_distance_ratio':None})
    pairs=[]
    for a,b in (_vp_combinations(fs,2) if "C-100" in requested else ()):
        common=set(_vp_vertices(a))&set(_vp_vertices(b))
        if b in ns[a]:
            if len(common)!=1:break
            pairs.append((a,b,next(iter(common))))
    else:
        if 3<=len(pairs)<=6:
            pairs.sort(key=lambda x:(-x[2].p.y,x[0].letter,x[1].letter))
            height=max(v.p.y for h in fs for v in _vp_vertices(h))-min(v.p.y for h in fs for v in _vp_vertices(h))
            gaps=[pairs[i][2].p.y-pairs[i+1][2].p.y for i in range(len(pairs)-1)]
            if height>0 and all(gap>=0.08*height for gap in gaps):
                records=[{'pair':[a.letter,b.letter],'contact_vertex':_vp_position(v),'y':v.p.y} for a,b,v in pairs]
                yield emit('C-100',len(pairs),'List every pair of regions that touch only at a single vertex, sharing no edge, ordered from the highest such vertex to the lowest.', '; '.join(f'({a.letter}, {b.letter})' for a,b,v in pairs),{'ordered_pairs':records,'consecutive_vertical_gaps':gaps,'diagram_height':height,'minimum_vertical_gap_fraction':0.08,'ties_allowed':False})
    # Connected unions: sample deterministically, never enumerate a complete factorial batch.
    groups=[]
    for f in (fs if requested & {"C-031","C-094","C-101"} else ()):
        for k in union_sizes:
            group=[f]
            while len(group)<k:
                frontier=sorted({e.reverse.leftFace for h in group for e in h.edges if e.reverse.leftFace.bounded and e.reverse.leftFace not in group},key=lambda x:x.letter)
                if not frontier:break
                group.append(frontier[0])
            if len(group)==k:groups.append(group)
    for group in groups:
        try:u=_vp_helpers.merge(group)
        except ValueError:continue
        original=set(v for f in group for v in _vp_corners(f))
        union_vertices=set(_vp_corners(u))
        title=', '.join(f.letter for f in group);n=len(group)
        lost=original-union_vertices
        yield emit('C-094',n,f'Let U be the union of regions {title}. How many vertices of these regions are not vertices of U? Count each distinct point once.',str(len(lost)),{'source_regions':_vp_labels(group),'source_distinct_vertex_count':len(original),'union_vertex_count':len(union_vertices),'lost_vertices':[_vp_position(v) for v in sorted(lost,key=lambda x:x.num)]})
        shared=set(_vp_vertices(group[0]))&set(_vp_vertices(group[1]))
        if shared:
            v=max(shared,key=lambda v:v.p.y)
            if desc[v] and sum(abs(x.p.y-v.p.y)<.02 for x in shared)==1:
                yield emit('C-031',n,f'Let U be the union of regions {title}. Let v₁ be the topmost point where the boundaries of regions {group[0].letter} and {group[1].letter} meet. Is v₁ a vertex of U?', 'Yes' if v in union_vertices else 'No',{'source_regions':_vp_labels(group),'selected_vertex':_vp_position(v),'is_union_vertex':v in union_vertices})
        external=[f for f in fs if f not in group]
        un=_vp_neighbors(u,external)
        yield emit('C-101',n,f'Let U be the union of regions {title}. Which regions touch U only at a vertex, without sharing an edge with U? Enter “None” if there are none.',_vp_names(un),{'source_regions':_vp_labels(group),'vertex_only_neighbors':_vp_labels(un)})

