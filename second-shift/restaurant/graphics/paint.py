"""Original illustrations for the restaurant props. Run with Python 3, Pillow, numpy.
Fonts: Debian fonts-open-sans and fonts-dejavu-core. All prices and basket contents are fictional.
"""
from pathlib import Path
from math import sin, cos, pi
from random import Random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

out = Path(__file__).resolve().parent
r = Random(2317)
rng = np.random.default_rng(2317)
gold, red, black, cream = '#ffbc0d', '#bc181f', '#272320', '#fff8e9'


def text(im, x, y, msg, size, color=black, weight='ExtraBold', anchor='lm'):
    font = ImageFont.truetype('/usr/share/fonts/truetype/open-sans/OpenSans-'+weight+'.ttf', size)
    if '₽' in msg:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
    ImageDraw.Draw(im).text((x,y),msg,font=font,fill=color,anchor=anchor)


def arches(im,x,y,w):
    d = ImageDraw.Draw(im)
    for sign in (-1,1):
        p = [(x+sign*w*(.25+.25*cos(t)),y+w*(.4-.82*sin(t))) for t in np.linspace(0,pi,80)]
        q = [(x+sign*w*(.255+.135*cos(t)),y+w*(.4-.74*sin(t))) for t in np.linspace(pi,0,80)]
        d.polygon(p+q, gold)


def stamp(im, food, x,y,w):
    f = food.resize((w,round(food.height*w/food.width)),Image.Resampling.LANCZOS)
    im.paste(f,(int(x-w/2),int(y-f.height/2)),f)


def burger(kind):
    im = Image.new('RGBA',(800,640))
    d = ImageDraw.Draw(im)
    # Layered bun and filling contours use different frequencies of edge roughness.
    def layer(y,h,radius,color,curve=0,rough=1,grain=.045,fold=0):
        width = 2*radius
        xx = np.arange(width)/radius-1
        top = curve*(1-np.sqrt(1-xx**2))
        edge = np.maximum(0,(abs(xx)-.91)/.09)**2
        noise = lambda: sum(np.interp(np.arange(width),np.linspace(0,width,n),
                            rng.normal(0,rough,n)) for n in (16,83,290))
        top = top+edge*15+noise()
        bottom = h-20*xx**2-edge*14+noise()+fold*np.maximum(0,1-abs(xx-.36)*3)
        py,px = np.mgrid[-40:h+90,:width]
        alpha = (py>=top)&(py<=bottom)
        f = (py-top)/np.maximum(bottom-top,1)
        light = .81+.22*np.cos((xx+.22)*2.7)+.21*np.cos((f-.37)*4)
        light += rng.normal(0,grain,f.shape)
        rgb = light[...,None]*np.array(color)
        if curve:
            rgb += np.array([4,26,34])*np.exp(-((f-.92)*10)**2)[...,None]
        img = Image.fromarray(np.dstack((rgb.clip(0,255),255*alpha)).astype('uint8'))
        im.paste(img,(400-radius,y-40),img)
    def meat(y):
        fried = kind=='chicken'
        layer(y,111,364,(192,98,19) if fried else (96,46,22),rough=4,grain=.19)
        for i in range(3300):
            x = r.randrange(56,745)
            z = y+r.randint(11,84)-int(((400-x)/355)**2*17)
            w = r.randint(1,7)
            d.ellipse((x,z,x+w*1.6,z+w),r.choice(['#f8bc47','#9d500e','#d98011'] if fried
                              else ['#391408','#663620','#924627','#4e2112','#bf7743']))
    def salad(y):
        for i in range(110):
            x = r.randrange(44,750)
            z = y+r.randrange(-20,25)
            freq = r.uniform(.054,.23)
            slope = r.uniform(-.45,.45)
            pts = [(x+j,z+11*sin(freq*j+x)+slope*j+r.uniform(-2,2)) for j in range(-32,33,3)]
            d.line(pts,fill=r.choice(['#92ae16','#679910','#4d7411','#a8c811']),width=19)
            d.line(pts,fill=r.choice(['#acde16','#9bbc33','#deed72']),width=3)
    layer(451,132,355,(225,142,58),rough=.8)
    salad(455)
    meat(354)
    layer(327,47,371,(255,160,14),rough=.8,fold=68)
    if kind=='double':
        meat(251)
        layer(225,50,365,(255,167,11),rough=.8,fold=51)
    else:
        layer(284,63,346,(196,31,9),rough=2)
    salad(242 if kind=='double' else 265)
    layer(188 if kind=='double' else 214,50,345,(249,217,154),rough=2)
    y = 17 if kind=='double' else 43
    layer(y,206,360,(223,125,39),curve=142,rough=.52)
    for i in range(174):
        x = r.uniform(-.91,.91)
        z = y+154*(1-(1-x*x)**.5)+r.uniform(11,99)
        a = r.uniform(-1.6,1.6)
        for dy,c in [(3,'#b95d19'),(0,'#fff0b0')]:
            d.line((400+360*x,z+dy,400+360*x+13*cos(a),z+dy+9*sin(a)),c,width=5)
    return im


def fries():
    im = Image.new('RGBA',(500,640))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((51,168,449,510),38,red)
    for i in range(39):
        x = r.randrange(55,445)
        z = r.randrange(20,201)
        u = 250+.62*(x-250)
        d.line((x,z,u,429),'#a35512',width=30)
        d.line((x-5,z,u-5,429),r.choice(['#ffcc39','#ffb714','#fca80f']),width=23)
        d.line((x-13,z,u-13,429),'#ffe885',width=5)
        d.ellipse((x-15,z-5,x+8,z+5),'#ffe99a')
    for x in range(34,467):
        t = (x-250)/216
        c = round(195+30*cos(t*3+1))
        d.line((x,189+90*(1-t*t),250+169*t,598-14*t*t),(c,16,24),width=2)
    arches(im,250,425,213)
    return im


def cup(coffee):
    im = Image.new('RGBA',(460,680))
    d = ImageDraw.Draw(im)
    y = 110 if coffee else 150
    if not coffee:
        d.line((231,190,325,6),red,26)
        d.line((230,190,324,6),'white',11)
    for x in range(38,423):
        t = (x-230)/192
        v = .83+.16*cos(2.7*t+.82)
        c = (67,39,26) if coffee else (255,252,239)
        d.line((x,y,230+146*t,651-22*t*t),tuple(round(i*v) for i in c),width=2)
    for j in range(3):
        c = '#29221e' if coffee else '#ebded0'
        d.rounded_rectangle((17-j*6,y-72+j*23,443+j*6,y-41+j*23),11,c)
        d.line((30,y-69+j*23,430,y-69+j*23),'#857870' if coffee else 'white',4)
    if coffee:
        text(im,230,372,'McCafé',68,cream,'ExtraBoldItalic','mm')
        d.arc((113,364,366,433),0,169,gold,6)
    else:
        arches(im,230,370,223)
    return im


double, chicken, classic = map(burger,['double','chicken','classic'])
potato, hot, cold = fries(),cup(True),cup(False)


def gradient(w,h,a,b):
    img = Image.new('RGB',(1,2))
    img.putdata([a,b])
    return img.resize((w,h))


def shadow(im,x,y,w,c):
    blur = Image.new('RGBA',im.size)
    ImageDraw.Draw(blur).ellipse((x-w//2,y-w//18,x+w//2,y+w//18),c)
    blur = blur.filter(ImageFilter.GaussianBlur(radius=w//34))
    im.paste(blur,(0,0),blur)


def pill(im,x,y,w,h,bg,msg,size,fg):
    ImageDraw.Draw(im).rounded_rectangle((x,y,x+w,y+h),h//2,bg)
    text(im,x+w//2,y+h//2-3,msg,size,fg,anchor='mm')


def board():
    im = gradient(1720,940,(255,197,26),(250,146,11))
    d = ImageDraw.Draw(im)
    d.ellipse((812,-110,1962,1040),'#e62f1d')
    pill(im,72,81,326,82,black,'НОВИНКА',44,cream)
    text(im,64,298,'Двойной',143)
    text(im,64,446,'чеддер',143)
    text(im,72,584,'Две котлеты. Больше сыра.',47,black,'Semibold')
    pill(im,66,691,424,166,red,'249 ₽',104,'white')
    shadow(im,1216,814,870,'#8a1b10')
    stamp(im,double,1225,492,993)
    im.save(out/'special.png')
    im = Image.new('RGB',(1720,940),'#fffaf0')
    d = ImageDraw.Draw(im)
    text(im,62,107,'Бургеры',110)
    arches(im,1585,111,113)
    d.line((65,209,1650,209),gold,10)
    for i,(name,price,pic) in enumerate([('Чизбургер',99,classic),('Чикен люкс',159,chicken),('Двойной',249,double)]):
        x=303+557*i
        if i:
            d.line((x-278,286,x-278,853),'#e8ddd0',3)
        shadow(im,x,605,401,'#dfba8e')
        stamp(im,pic,x,467,455)
        text(im,x,710,name,62,black,anchor='mm')
        text(im,x,823,str(price)+' ₽',72,red,anchor='mm')
    im.save(out/'burgers.png')
    im = gradient(1720,940,(16,83,60),(7,47,38))
    text(im,68,128,'МакКомбо',124,'white')
    text(im,72,275,'Бургер, картофель фри',47,cream,'Semibold')
    text(im,72,344,'и напиток на выбор',47,cream,'Semibold')
    pill(im,66,446,543,156,gold,'от 299 ₽',94,black)
    text(im,72,820,'Добавьте соус за 35 ₽',48,cream)
    shadow(im,1207,819,927,'#001d10')
    stamp(im,cold,1436,397,428)
    stamp(im,potato,950,419,409)
    stamp(im,classic,1168,625,710)
    im.save(out/'combo.png')
    im = gradient(1720,940,(70,40,26),(35,22,18))
    d=ImageDraw.Draw(im)
    d.ellipse((1080,87,1980,1067),'#bd7140')
    text(im,64,123,'McCafé',126,cream,'ExtraBoldItalic')
    d.arc((92,134,541,241),0,164,gold,9)
    text(im,706,240,'0,2 л',36,cream,'Semibold','mm')
    text(im,943,240,'0,3 л',36,cream,'Semibold','mm')
    for i,(title,p1,p2) in enumerate([('Американо',99,119),('Капучино',129,159),('Латте',139,169),('Какао',119,149)]):
        y=341+i*139
        d.line((71,y-67,1042,y-67),'#975c42',2)
        text(im,71,y,title,68,'white','Bold')
        for x,p in [(706,p1),(943,p2)]:
            text(im,x,y,str(p)+' ₽',54,gold,anchor='mm')
    shadow(im,1381,853,520,'#673714')
    stamp(im,hot,1407,471,514)
    im.save(out/'coffee.png')


def terminal():
    im=Image.new('RGB',(900,1600),'#fffdfa')
    d=ImageDraw.Draw(im)
    arches(im,111,95,115)
    text(im,850,95,'РУС   ·   ENG',28,black,'Bold','rm')
    d.rectangle((0,197,900,1049),gold)
    text(im,450,307,'Время обеда!',95,anchor='mm')
    shadow(im,457,935,762,'#b26a09')
    stamp(im,potato,251,653,320)
    stamp(im,cold,673,624,314)
    stamp(im,double,479,773,574)
    text(im,450,1166,'Где будете есть?',61,anchor='mm')
    pill(im,51,1275,379,142,gold,'В ресторане',42,black)
    pill(im,470,1275,379,142,gold,'С собой',42,black)
    text(im,450,1511,'Коснитесь экрана, чтобы начать',34,'#5b5149','Semibold','mm')
    im.save(out/'welcome.png')
    im=Image.new('RGB',(900,1600),'#f6f5f2')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,900,166),'white')
    arches(im,92,81,99)
    text(im,206,81,'Меню',59)
    text(im,850,81,'В ресторане',31,black,'Bold','rm')
    d.rectangle((0,181,900,397),'#154734')
    text(im,44,246,'МакКомбо',61,'white')
    text(im,44,333,'от 299 ₽',52,gold)
    stamp(im,cold,779,279,122)
    stamp(im,potato,594,280,130)
    stamp(im,double,691,307,216)
    for x,name,w in [(33,'Хиты',142),(192,'Бургеры',192),(402,'Картофель',229),(649,'Напитки',210)]:
        pill(im,x,434,w,78,gold if x==33 else 'white',name,30,black)
    for i,(title,price,pic) in enumerate([('Чизбургер',99,classic),('Чикен люкс',159,chicken),
                                         ('Двойной',249,double),('Фри',109,potato)]):
        x,y=35+427*(i%2),551+389*(i//2)
        d.rounded_rectangle((x,y,x+402,y+362),24,'white')
        stamp(im,pic,x+201,y+119,145 if pic==potato else 256)
        text(im,x+29,y+235,title,36,black,'Bold')
        text(im,x+29,y+304,str(price)+' ₽',39)
        pill(im,x+304,y+261,72,72,gold,'+',47,black)
    d.rectangle((0,1350,900,1600),'white')
    text(im,47,1410,'Мой заказ   ·   2 позиции',32,black,'Semibold')
    text(im,847,1410,'208 ₽',36,black,anchor='rm')
    pill(im,37,1464,826,106,'#14694b','Перейти к оплате',39,'white')
    im.save(out/'order.png')


if __name__ == '__main__':
    board()
    terminal()
