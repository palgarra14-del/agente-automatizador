"""Independent numerical geometry checks for native math scenes."""
import math

def tusi_point(theta,radius=1.0):
    """Rolling circle of radius r inside 2r circle: exact straight-line locus."""
    center=(radius*math.cos(theta),radius*math.sin(theta))
    point=(center[0]+radius*math.cos(-theta),center[1]+radius*math.sin(-theta))
    return center,point
