"""Restaurant displays. Run graphics/paint.py only when changing the illustrations."""
from kit import *


def display(name, xyz, width, height, brightness):
    # The emitting surface also carries a subtle reflection from the room.
    material = mat('Display • '+name, '#070a0d', .18)
    tree = material.node_tree
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Specular IOR Level'].default_value = .22
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.location = (-380, 0)
    image = bpy.data.images.load(str(Path(__file__).parent/'graphics'/(name+'.png')))
    image.pack()
    texture.image = image
    texture.extension = 'EXTEND'
    tree.links.new(texture.outputs[0], shader.inputs['Emission Color'])
    night(shader.inputs['Emission Strength'], brightness, .46*brightness)
    corners = [(0,0), (1,0), (1,1), (0,1)]
    obj = mesh('LCD • '+name, [((u-.5)*width,0,(v-.5)*height) for u,v in corners],
               [(0,1,2,3)],material)
    obj.location = xyz
    uv = obj.data.uv_layers.new(name='Screen')
    for loop, xy in zip(uv.data, corners):
        loop.uv = xy
    return obj


def build():
    collection('Menus • ceiling rail')
    dark = mat('Display • graphite alloy','#25282b',.36,.62)
    trim = mat('Display • machined edges','#9a9d9f',.22,.81)
    rim = mat('Display • glass border','#0d0f11',.15)
    rubber = mat('Display • EPDM','#181919',.58)
    mint = mat('Display • ready','#74ffbf',.22,0,1.9)
    shell = mat('Kiosk • ivory enamel','#f6f4ea',.28,.08)
    plastic = mat('Kiosk • keycaps','#545957',.38)
    scanner = mat('Kiosk • scanner window','#381826',.11,.29)
    yellow = mat('Kiosk • accent','#ffb500',.32,.08,.23)
    red = mat('Kiosk • stop','#d44a3a',.43)
    green = mat('Kiosk • OK','#56ae73',.43)
    lcd = mat('Kiosk • POS LCD','#174853',.17,0,.62)
    blue = mat('Kiosk • lens','#133146',.12,.28)
    paper = mat('Kiosk • thermal paper','#fffeee',.63)

    box('Cable tray',(-1.98,4.745,3.126),(6.626,.093,.076),dark,.008)
    for i, face in enumerate(('special','burgers','combo','coffee')):
        x = -5.4+1.71*(i+.5)
        box('VESA bracket',(x,4.739,2.89),(.176,.081,.51),dark,.01)
        box('Rear enclosure',(x,4.69,2.755),(1.59,.07,.839),rubber,.019)
        box('Panel • anodised rim',(x,4.647,2.755),(1.704,.063,.95),dark,.008)
        box('Panel • glazing',(x,4.613,2.755),(1.696,.008,.94),rim,.003)
        display(face,(x,4.608,2.755),1.668,.9116,1.25)
        box('Status',(x+.787,4.608,2.292),(.012,.002,.003),mint,.001)
        for dx in (-.48,.48):
            xx = x+dx
            cyl('Suspension tube',(xx,4.746,3.391),.015,.508,dark,.001)
            cyl('Ceiling plate',(xx,4.746,3.64),.058,.02,dark,.002)
            cyl('Compression nut',(xx,4.746,3.179),.025,.031,trim,.002,n=8)
        line('Cable loop',[(x-.345,4.73,3.135),(x-.345,4.75,3.29),
                           (x-.404,4.745,3.365),(x-.464,4.745,3.4),
                           (x-.464,4.745,3.645)],.005,rubber)

    for index,(x,face) in enumerate(((-4.92,'welcome'),(-3.72,'order'))):
        collection('Menus • kiosk %02d'%(index+1))
        # Intrinsic coordinates in metres around the pedestal.
        def block(name,u,v,z,w,d,h,material,b=.003):
            return box(name,(x+u,.22+v,z),(w,d,h),material,b)
        def caption(msg,u,v,z,h,material):
            return label('Kiosk • '+msg,msg,(x+u,.22+v,z),h,material)
        block('Non-slip base',0,0,.008,.61,.504,.016,rubber,.007)
        block('Steel plinth',0,0,.03,.63,.52,.034,trim,.014)
        block('Skirt',0,.018,.072,.401,.225,.06,dark,.022)
        block('Pedestal',0,.027,.461,.36,.19,.772,shell,.025)
        block('Maintenance panel',0,.121,.443,.315,.009,.603,trim)
        block('Access hatch',0,.127,.443,.308,.005,.595,shell,.002)
        block('Toe rail',0,-.076,.125,.318,.026,.067,trim,.006)
        block('Kiosk • spine',0,.073,1.346,.438,.137,1.228,dark,.034)
        block('Rear moulding',0,.101,1.398,.527,.103,1.21,shell,.035)
        for i in range(9):
            block('Vent',0,.152,1.894-.012*i,.235,.004,.005,dark,.0015)
        block('Kiosk • enclosure',0,0,1.393,.598,.212,1.296,shell,.033)
        block('Display recess',0,-.097,1.52,.553,.036,.957,trim,.014)
        block('Touch bezel',0,-.103,1.52,.548,.03,.952,rim,.013)
        display(face,(x,.101,1.52),.486,.864,.99)
        for radius,depth,material in [(.008,-.118,plastic),(.005,-.12,blue)]:
            cyl('Ambient sensor',(x,.22+depth,1.973),radius,.003,material,.0006,(pi/2,0,0))
        block('Soft status light',0,-.105,2.012,.128,.004,.006,mint,.002)
        block('Service panel',0,-.102,.897,.555,.057,.27,dark,.019)
        block('Receipt surround',-.125,-.132,.929,.214,.018,.062,trim,.007)
        block('Printer aperture',-.125,-.141,.929,.173,.006,.02,rim)
        caption('ЧЕК',-.125,-.131,.992,.026,shell)
        if index == 0:
            # At the welcome screen a previous guest left their ticket.
            box('Receipt curl',(x-.125,.065,.903),(.079,.001,.056),paper,.0003,(-.42,0,0))
            label('Printed receipt','№ 017', (x-.125,.064,.903),.014,dark,
                  (pi/2-.42,0,0))
        block('Barcode surround',-.125,-.132,.836,.158,.02,.067,rubber,.007)
        block('Scanner glass',-.125,-.142,.838,.131,.006,.042,scanner)
        block('Scan line',-.125,-.146,.84,.105,.001,.001,red,.0003)
        block('Paper tray',-.125,-.169,.79,.226,.098,.016,trim,.007)
        block('Tray lip',-.125,-.215,.8,.225,.012,.02,trim,.005)
        # Card reader tilted towards the guest. Build all controls in its frame.
        block('Reader mount',.129,-.152,.904,.115,.076,.133,rubber,.01)
        angle = radians(-28)
        def key(name,u,v,z,w,d,h,material,b=.002):
            p = Vector((x+.129,.014,.904))+Matrix.Rotation(angle,3,'X') @ Vector((u,v,z))
            return box(name,p,(w,d,h),material,b,(angle,0,0))
        def legend(msg,u,v,z,h,material):
            p = Vector((x+.129,.014,.904))+Matrix.Rotation(angle,3,'X') @ Vector((u,v,z))
            label('POS • '+msg,msg,p,h,material,(pi/2+angle,0,0))
        key('Chip reader',0,0,0,.126,.055,.204,rubber,.016)
        key('Reader face',0,-.026,0,.115,.012,.191,plastic,.006)
        key('Pin display',0,-.033,.052,.098,.006,.063,lcd)
        key('Reader indicator',0,-.037,.074,.038,.002,.003,mint,.0007)
        legend('ГОТОВ' if not index else '208,00 ₽',0,-.037,.048,.014,shell)
        for j in range(4):
            for i in range(4):
                material = (red,yellow,green,green)[j] if i==3 else dark
                key('Pin key',.024*(i-1.5),-.035,.001-j*.021,.021,.009,.017,material)
                legend(('123×','456←','789•','*0#✓')[j][i],.024*(i-1.5),-.03965,.001-j*.021,.011,shell)
        key('Card slot',0,-.033,-.086,.072,.005,.006,rim)
        key('Slot LED',0,-.036,-.08,.054,.001,.0017,mint,.0004)
        caption('ЗАКАЗ  0'+str(index+1),0,-.069,.643,.041,dark)
        block('Gold band',0,-.068,.593,.205,.002,.008,yellow,.001)

        # Gold arches on the rear service door and a recessed pull below them.
        from counter import arches
        arches(x,.348,.41,.178,yellow)
        block('Service pull',0,.129,.251,.14,.012,.026,dark,.005)
        block('Service lock',0,.136,.252,.098,.006,.011,trim,.002)
