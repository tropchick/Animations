"""Checkout and kitchen. Dimensions in metres, guests approach from -Y."""
from kit import *
import math
from math import sin, cos, pi

def arches(x, y, z, width, material):
    """Two tapered arches, with the narrow central leg shared."""
    # The upper and lower boundaries use different oval profiles.
    left = [(-.225 + .275*cos(a), .86*sin(a))
            for a in (pi*(1-i/36) for i in range(37)) if -.225+.275*cos(a)<0]
    p = left + [(0, .86*math.sqrt(1-(.225/.275)**2))] + [(-u,v) for u,v in reversed(left)]
    for side in (1, -1):
        for i in range(25):
            a = pi*i/24
            p.append((side*.216 + .172*cos(a), .779*sin(a)))
    data = bpy.data.curves.new('Double arch • extrusion','CURVE')
    data.dimensions = '2D'
    data.fill_mode = 'BOTH'
    data.extrude = .009*width
    data.bevel_depth = .005*width
    sp = data.splines.new('POLY')
    sp.points.add(len(p)-1)
    for pt,(u,v) in zip(sp.points,p):
        pt.co = (width*u,width*v,0,1)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new('Golden arches',data)
    link(obj)
    obj.location = (x,y,z)
    obj.rotation_euler.x = pi/2
    data.materials.append(material)
    return obj


def build():
    collection('Counter • oak and quartz')
    steel = mat('304 stainless','#a9aeb0',.29,.83)
    mirror = mat('Polished edging','#c7c9c8',.16,.9)
    dark = mat('Powder coat','#202123',.37,.32)
    coal = mat('Rubber gasket','#111216',.55)
    graphite = mat('Graphite ABS','#313338',.38)
    glass = mat('Dark LCD glass','#12232b',.13,.14,.15)
    milk = mat('Porcelain','#f9f4e3',.36)
    paper = mat('Printed paper','#ecdfc3',.67)
    red = mat('Enamel red','#af1822',.31)
    amber = mat('Arch yellow','#ffbb0b',.32,0,.91)
    glow = mat('Counter LED','#ffd48a',.26,0,4)
    ice = mat('LCD text','#beeff4',.36,0,1.3)
    mint = mat('Confirmation','#59d69b',.4,0,.7)
    quartz = mat('Limestone quartz','#ded6c9',.29,0,0,.00013,360)
    woods = [mat('Walnut %d'%i,c,.4,0,0,.00011,170) for i,c in enumerate(
        ('#875535','#995d39','#985b34','#905b3d','#885337'))]
    x0=-1.975
    box('Kick',(x0,3.8,.08),(7.13,.64,.16),dark,.011)
    box('Counter carcass',(x0,3.765,.537),(7.19,.783,.806),coal,.01)
    for i in range(95):
        box('Walnut batten',(-5.5+.075*i,3.352,.533),(.065,.049,.79),
            woods[(i*i+3*i+i//7)%5],.004)
    box('Pickup end panel',(1.614,3.75,.531),(.041,.81,.795),woods[1],.005)
    box('Stainless plinth',(x0,3.36,.137),(7.2,.068,.042),steel,.003)
    box('Shadow gap',(x0,3.725,.94),(7.2,.77,.056),dark,.004)
    box('Warm inset',(x0,3.333,.936),(7.166,.021,.015),glow,.003)
    box('Stone worktop',(x0,3.74,.989),(7.25,.88,.062),quartz,.012)
    area('Counter wash',(x0,3.305,.937),(x0,3.49,.18),20,'#ffc586',7,.026)
    box('Enamel sign',(0.79,3.295,.535),(.67,.065,.66),red,.032)
    arches(.79,3.258,.332,.50,amber)
    box('Order sign',(-2.44,3.296,.545),(2.32,.064,.42),dark,.024)
    label('Order here','ЗАКАЗ   /   ORDER',(-2.44,3.258,.55),.177,milk)

    for i,x in enumerate((-4.64,-2.62,-.69)):
        collection('Counter • register %d'%(i+1))
        box('Drawer',(x,3.9,1.071),(.44,.436,.102),graphite,.013)
        box('Till seam',(x,4.118,1.074),(.419,.006,.077),coal,.002)
        cyl('Lock',(x,4.125,1.075),.012,.013,mirror,.001,(pi/2,0,0))
        box('Swivel foot',(x,3.89,1.135),(.25,.25,.034),coal,.01)
        cyl('Mount',(x,3.88,1.269),.052,.254,dark,.006)
        cyl('Tilt pivot',(x,3.886,1.354),.048,.204,steel,.003,(0,pi/2,0))
        box('Crew display',(x,3.978,1.376),(.398,.064,.261),coal,.016,(-.28,0,0))
        box('Crew LCD',(x,4.012,1.366),(.367,.005,.222),glass,.002,(-.28,0,0))
        box('Check display',(x,3.783,1.342),(.351,.063,.219),dark,.013)
        box('Check LCD',(x,3.749,1.342),(.326,.006,.19),glass,.002)
        label('Order ID','ЗАКАЗ   •   10%d'%(i+1),(x,3.744,1.4),.027,ice)
        box('Divider',(x,3.743,1.369),(.28,.002,.0016),mint)
        label('Total','%d ₽'%(385+60*i),(x,3.742,1.322),.057,milk)
        box('Thermal printer',(x+.31,3.98,1.112),(.154,.19,.184),graphite,.019)
        box('Paper feed',(x+.31,3.976,1.204),(.113,.012,.006),coal,.002)
        box('Receipt',(x+.31,3.966,1.233),(.081,.001,.064),paper,0,(.31,0,0))
        for j,text in enumerate(('ЗАКАЗ   10%d'%(i+1),'СУММА   %d ₽'%(385+60*i),'•  •  •  •  •  •')):
            h=.017-j*.015
            label('Receipt',text,(x+.31,3.966-h*sin(.31)-.0007,1.233+h*cos(.31)),
                  .009,coal,(pi/2+.31,0,0))
        cyl('Printer LED',(x+.31,3.884,1.152),.004,.003,mint,0,(pi/2,0,0),12)
        # Payment terminal. Its face looks up and toward the customer.
        tx=x+.244
        cyl('PIN base',(tx,3.486,1.035),.076,.03,dark,.005)
        cyl('PIN post',(tx,3.486,1.118),.025,.148,steel,.002)
        a=.57
        def pin(name, u,v,w, size,material,r=.002):
            box(name,(tx+u,3.486+v*cos(a)-w*sin(a),1.2+v*sin(a)+w*cos(a)),
                size,material,r,(a,0,0))
        def pin_text(text,u,v,w,size,material):
            label('PIN legend',text,(tx+u,3.486+v*cos(a)-w*sin(a),1.2+v*sin(a)+w*cos(a)),
                  size,material,(a,0,0))
        pin('Card reader',0,0,0,(.108,.211,.05),graphite,.011)
        pin('Slot',0,-.106,0,(.09,.002,.007),coal,.001)
        pin('PIN screen',0,.048,.026,(.089,.082,.005),glass)
        pin('Tap symbol',0,.045,.029,(.056,.004,.001),mint,0)
        pin_text('ОПЛАТА',0,.068,.029,.012,ice)
        pin_text('%d ₽'%(385+60*i),0,.027,.029,.014,milk)
        for j in range(4):
            for k in range(3):
                pin('Key',(k-1)*.029,-.011-j*.023,.028,(.024,.018,.009),
                    (red,amber,mint)[k] if j==3 else steel)
                if j<3:
                    pin_text(str(j*3+k+1),(k-1)*.029,-.011-j*.023,.0327,.014,coal)
                else:
                    pin_text(('×','0','OK')[k],(k-1)*.029,-.011-j*.023,.0327,.012,coal)
        line('Cable',[(tx,3.52,1.17),(tx-.03,3.59,1.08),
            (tx-.051,3.632,1.027),(x+.11,3.807,1.024)],.004,coal)

    collection('Counter • service kitchen')
    # Rear production line, full-width stand and reflective backsplash.
    box('Splash',(-1.99,7.454,1.554),(7.1,.048,1.45),steel,.008)
    box('Base cabinets',(-1.99,6.99,.485),(7.08,.87,.824),dark,.011)
    box('Prep bench',(-1.99,6.98,.919),(7.11,.961,.066),steel,.012)
    for j in range(10):
        x=-5.18+.706*j
        box('Door',(x,6.544,.487),(.699,.045,.79),steel,.006)
        box('Grip',(x,6.5,.796),(.31,.05,.033),mirror,.009)
        box('Joint',(x-.353,7.426,1.612),(.009,.013,1.3),dark)
    # Fry line on the left. The baffles continue behind the canopy lip.
    box('Ventilation hood',(-3.946,6.968,2.218),(3.04,1.02,.315),steel,.018)
    box('Baffle recess',(-3.946,7.282,1.833),(3.01,.26,.532),dark,.008)
    for j in range(35):
        box('Extractor fin',(-5.395+.085*j,7.14,1.833),(.032,.098,.5),steel,.004,(0,0,.5))
    box('Hood light',(-3.946,6.57,2.055),(2.93,.11,.015),glow,.003)
    area('Fryer worklight',(-3.946,6.591,2.025),(-3.946,6.97,.944),48,'#ffe9cb',2.88,.16)
    for j in range(3):
        x=-4.98+.98*j
        box('Fryer',(x,6.96,1.072),(.949,.84,.24),steel,.012)
        box('Vat',(x,6.944,1.19),(.867,.66,.017),coal,.007)
        box('Control fascia',(x,6.533,1.063),(.884,.018,.151),dark,.006)
        for k in (-1,1):
            u=x+.217*k
            box('Timer',(u,6.519,1.066),(.192,.015,.077),glass,.005)
            label('Countdown','0%d:2%d'%(2-j,3+k),(u,6.507,1.066),.05,amber)
            cyl('Dial',(u+.146,6.5,1.066),.034,.046,steel,.004,(pi/2,0,0))
            box('Basket',(u,6.937,1.212),(.376,.56,.056),dark,.005)
            box('Rim',(u,6.937,1.244),(.384,.574,.012),mirror,.004)
            box('Basket insert',(u,6.937,1.25),(.362,.546,.006),graphite)
            for s in (-1,1):
                line('Bent wire',[(u+s*.105,6.663,1.214),(u+s*.02,6.59,1.337),
                                   (u+s*.012,6.4,1.405)],.007,mirror)
            line('Bakelite',[(u,6.505,1.367),(u,6.281,1.449)],.025,coal)

    collection('Counter • heated pass')
    # Pass-through warming rack and prepared orders.
    for x in (-2.32,-.51):
        for y in (6.628,7.236):
            box('Upright',(x,y,1.455),(.046,.047,1.007),mirror,.004)
    for j in range(3):
        z=1.145+.333*j
        box('Hot shelf',(-1.415,6.927,z),(1.86,.701,.054),steel,.008)
        box('Trim',(-1.415,6.572,z),(1.699,.014,.028),dark,.003)
        box('Heat rail',(-1.415,6.71,z+.257),(1.784,.162,.065),dark,.008)
        box('Heating element',(-1.415,6.68,z+.218),(1.741,.058,.015),glow,.003)
        area('Pass light',(-1.415,6.68,z+.206),(-1.415,6.91,z),9,'#ffb25d',1.68,.125)
        for k in range(6):
            x=-2.107+k*.277
            for n in range((k*7+3*j)%4):
                h=z+.055+.057*n
                box('Carton bottom',(x,6.838,h),(.195,.174,.053),paper,.009)
                box('Carton lid',(x,6.838,h+.016),(.199,.178,.028),
                    (red,amber,milk)[(j+k)%3],.007)
    box('Top rail',(-1.415,6.931,2.104),(1.862,.71,.086),steel,.008)
    for j in range(3):
        box('Lane number',(-2.01+.59*j,6.572,2.102),(.11,.012,.057),coal,.003)
        label('Lane number',str(j+1),(-2.01+.59*j,6.563,2.102),.056,ice)
    collection('Counter • soda fountain')
    box('Soda casing',(.58,7.035,1.562),(1.814,.705,1.216),steel,.026)
    box('Nozzle bay',(.58,6.65,1.334),(1.665,.1,.572),dark,.012)
    box('Drip tray',(.58,6.488,1.005),(1.78,.41,.097),dark,.013)
    for j in range(14):
        box('Grate',(.58,6.31+j*.023,1.057),(1.717,.011,.01),steel,.002)
    box('Dispenser',(.58,6.506,1.883),(1.78,.46,.559),dark,.018)
    box('Lightbox',(.58,6.265,2.006),(1.712,.032,.257),red,.014)
    arches(-.034,6.245,1.921,.193,amber)
    label('Cold drinks','ХОЛОДНЫЕ НАПИТКИ',(.68,6.24,2.006),.127,milk)
    blue=mat('Water','#1e86bf',.4,0,.4)
    for j,(color,title) in enumerate(((red,'COLA'),(coal,'ZERO'),(amber,'ORANGE'),
                                        (blue,'WATER'),(mint,'LIME'),(red,'COLA'),(amber,'TEA'))):
        x=-.121+j*.234
        box('Flavour',(x,6.259,1.738),(.203,.051,.172),color,.012)
        label('Drink ID',title,(x,6.23,1.74),.053,milk if color in (red,coal,blue) else dark)
        cyl('Tap',(x,6.433,1.552),.04,.119,coal,.007)
        cyl('Chrome trim',(x,6.433,1.576),.042,.022,mirror,.002)
        line('Valve',[(x,6.493,1.602),(x,6.531,1.554),(x,6.524,1.382),
                      (x,6.465,1.286)],.014,steel)
    # Right-hand service return with nested cups and lids.
    box('Return cabinet',(1.296,5.318,.487),(.608,1.375,.929),steel,.019)
    box('Return top',(1.296,5.318,.983),(.638,1.424,.062),quartz,.012)
    for i in range(3):
        x=1.119+i*.168
        h=.21+i*.085
        cyl('Cup dispenser',(x,4.757,1.14),.073,.251,dark,.006)
        cyl('Chrome ring',(x,4.757,1.254),.074,.022,mirror,.004)
        cyl('Cups',(x,4.757,1.264+h/2),.048,h,paper,.003)
        cyl('Interior',(x,4.757,1.265+h),.045,.002,graphite)
        for j in range(12+i*5):
            cyl('Rolled rim',(x,4.757,1.263+h-j*.014),.052,.005,milk,.001,n=20)
        cyl('Lids',(x,4.976,1.078),.055,.128,milk,.003)
