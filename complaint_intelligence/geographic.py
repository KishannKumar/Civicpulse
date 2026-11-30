from math import radians, sin, cos, asin, sqrt

def distance_m(lat1, lon1, lat2, lon2):
    a,b = radians(lat1), radians(lat2)
    dlat,dlon = b-a, radians(lon2-lon1)
    h = sin(dlat/2)**2 + cos(a)*cos(b)*sin(dlon/2)**2
    return 2*6371000*asin(sqrt(min(1,max(0,h))))
