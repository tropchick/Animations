from kit import *
def cameras():
    def camera(name,eye,aim,lens):
        assert name not in bpy.data.objects, name
        d=bpy.data.cameras.new(name)
        d.lens=lens;d.clip_start=.025;d.clip_end=185
        d.dof.focus_distance=(Vector(eye)-Vector(aim)).length
        o=link(bpy.data.objects.new(name,d))
        o.location=eye
        o.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    camera('Hall',(2.42,-6.54,1.59),(-.28,1.8,1.472),22)
    camera('Front',(-1.92,-1.63,1.628),(-1.935,4.58,1.57),28)
    camera('Window',(3.59,3.812,1.53),(4.932,-1.964,1.365),25)
    camera('Glass',(4.41,2.89,1.53),(5.59,1.62,1.44),32)
    camera('Kiosk',(-2.55,-1.84,1.412),(-4.243,.29,1.31),26)
    camera('Meal',(3.69,-1.215,1.15),(4.256,-1.896,.856),45)
    camera('Bag',(1.544,2.216,1.476),(.773,3.796,1.139),39)
    camera('Street',(4.24,1.601,1.665),(16,-3.,1.515),31)
    camera('Dining',(1.36,2.45,1.64),(-.69,-3.43,1.33),22)
    camera('Hero mark',(3.85,.62,1.5),(5.599,1.91,1.42),28)
    camera('Facade',(9.83,-11.03,1.668),(2.28,-2.62,1.83),24)
    camera('Arcade',(3.075,-6.47,1.443),(4.458,2.4,1.42),24)
    camera('Pass',(1.323,4.632,1.624),(.4,3.54,1.09),35)
    camera('Kitchen',(.83,4.65,1.493),(-2.252,6.943,1.36),22)
    camera('Wide',(.198,-6.28,1.513),(.12,1.,1.424),19)
    camera('Last order',(-.4,.02,1.359),(.7,3.63,1.33),30)
    camera('West',(2.43,-1.237,1.499),(-3.64,-3.762,1.451),26)
    camera('Lane',(-1.72,1.738,1.373),(4.56,-2.26,1.317),25)
    camera('Through',(1.24,2.36,1.457),(5.25,.25,1.426),25)
    camera('Mirror',(4.29,.53,1.619),(5.47,1.638,1.46),28)
