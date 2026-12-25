"""The two videos. This is the file to edit: words, timing, camera angles, which guess shows when.

A video is a list of shots. A shot has a length in frames (30 a second), layers (the 3D pictures) and words.
Layer:  show  'real' (the real box), 'table' (closing shot) or [(frame, guess)] (guesses melt from one to the next)
        t     [(first frame, last frame, second, second)]: which part of the recording plays. Jump only while the box is level.
        cam   [(frame, (angle, distance, height, look right, look up))]; side is +1 or -1 to match the angle, for the lights
        scan  [(frame, value)]: -0.1 is a closed box, 1.1 is a clear one
        tint  'orange' for Opus, 'blue' for Sonnet
        at    (left, width) of the picture, as a part of the screen
Word:   w(text, x, y, size, from frame, to frame); x and y are pixels on a 2560 x 1440 screen"""
WHITE,CORAL,RED,GREY=(255,255,255),(255,138,92),(255,90,79),(176,186,202)
def w(text,x,y,size,a,b=9999,color=WHITE,bold='Bold',width=2400,type=False,align='left',cross=False): return dict(text=text,x=x,y=y,size=size,a=a,b=b,color=color,bold=bold,width=width,type=type,align=align,cross=cross)
CLOSED,OPEN=-.1,1.1; HALF=(0,.5); RIGHT=(.5,.5)
def split(n,run,t,show,side=1,extra=(),left='Robot moves the box',right='Opus 5.6 guesses',slide=True,up=0.,cam=None,id='split'):
    a=60*side; c=cam or [(0,(a-6*side,.80,.27)),(n,(a+6*side,.74,.25))]; g=[(f,(v[0],v[1]*.78,v[2]*.78,*v[3:])) for f,v in c]
    return dict(id=id,n=n,slide=slide,layers=[dict(id='real',show='real',run=run,t=t,cam=c,side=side,at=HALF,up=up),dict(id='guess',show=show,run=run,t=t,cam=g,side=side,at=RIGHT,up=up)],
        words=[w(left,70,960 if up else 1310,56,6,bold='SemiBold'),w(right,1350,64,56,6,bold='SemiBold',color=CORAL),*extra])
def closing(guess,run,name,label,last,n=130):
    return dict(id='closing',n=n,layers=[dict(id='table',show='table',run=run,guess=guess,cam=[(0,(-7,.33,.27)),(n,(7,.30,.25))],at=(0,1))],
        words=[w(name,190,150,60,6,color=CORAL,bold='SemiBold'),w(label,190,225,104,8,color=CORAL),w('Really inside',1120,150,60,22,bold='SemiBold'),w('wrench, ball, toy car',1120,225,104,24),w(last,1280,1240,72,50,bold='SemiBold',align='centre')])

# ---------------------------------------------------------------- 1. The hammer that wasn't there
def feel(guess,move,a,b,name): # the force graph: white is the real arm, orange is what the guess would feel like
    return dict(guess=guess,move=move,joint=5,a=a,b=b),[w('What the arm feels',70,1090,60,a,b,bold='SemiBold'),w(f'What {name} would feel like',70,1180,60,a,b,color=CORAL,bold='SemiBold',width=900),w('force at one of its seven joints',70,1290,40,a,b,color=GREY,bold='Medium')]
UP=-.13
def matching():
    G=[feel('ball',0,6,106,'a ball'),feel('two',2,122,232,'two rollers'),feel('hammer',8,246,355,'a hammer')]
    s=split(355,'opus56',[(0,75,.6,2.6),(75,110,2.6,3.95),(110,200,9.5,12.5),(200,235,12.5,14.95),(235,325,39.3,42.3),(325,355,42.3,44.75)],[(0,'ball'),(110,'two'),(235,'hammer')],up=UP,right='Opus 5.6 tries an idea',id='match',extra=[
        w('a ball?',1350,150,100,6,106,cross=70),w('two rollers?',1350,150,100,126,232,cross=208),w('a hammer?',1350,150,100,250,350),*[x for _,W in G for x in W]])
    s['graph']=[g for g,_ in G]; return s
def lastmove():
    g,W=feel('hammer',9,4,110,'a hammer'); s=split(110,'opus56',[(0,85,44.8,47.75),(85,110,47.75,47.8)],[(0,'hammer')],side=-1,slide=False,up=UP,left='One last move to check',right='Opus 5.6 tries an idea',id='check',extra=[w('a hammer',1350,150,100,0),w('best match overall, 70% sure',1350,270,54,62,bold='Medium'),*W]); s['graph']=[g]; return s
def opening():
    s=split(140,'opus56',[(0,92,30.0,32.9),(92,140,32.9,34.1)],[(0,'hammer')],slide=False,id='hook',up=.07,cam=[(0,(66,.62,.24)),(140,(54,.60,.23))],left='',right='',extra=[
        w("What's in the box",70,70,60,-20,134,bold='SemiBold'),w('three things',70,145,132,-20,134),w('Claude Opus 5.6 says',1350,70,60,-20,134,color=CORAL,bold='SemiBold'),w('one hammer',1350,145,132,-20,134,color=CORAL),w('physics simulation',70,1360,38,-20,134,color=GREY,bold='Medium')])
    s['layers'][0]['scan']=[(0,OPEN)]; return s
V1=[opening(),
    dict(id='how',n=90,layers=[dict(id='real',show='real',run='opus56',t=[(0,90,4.1,6.95)],cam=[(0,(64,1.0,.34,-.21,.0)),(90,(56,.90,.30,-.19,.0))],side=1,at=(0,1))],
      words=[w('How did it get there?',150,400,140,3,86,width=1000),w("It can't see inside. It moves the box and feels the arm.",150,770,66,22,86,bold='Medium',width=900)]),
    matching(),lastmove(),
    closing('hammer','opus56',"Opus 5.6's guess",'a hammer','It did get the total weight right.')]

# ---------------------------------------------------------------- 2. Opus and Sonnet, same boxes
BLUE=(122,180,248)
def hue(run): return 'blue' if run.startswith('sonnet') else 'orange'
def ink(run): return BLUE if run.startswith('sonnet') else CORAL
def opener(n=120):
    """The three real things on the left, the four final answers on the right"""
    L=[dict(id='real',show='real',run='opus56',t=[(0,92,30.0,32.9),(92,n,32.9,33.8)],cam=[(0,(66,.64,.24)),(n,(54,.62,.23))],side=1,at=HALF,up=.07,scan=[(0,OPEN)])]
    W=[w("What's in the box",70,70,60,-20,bold='SemiBold'),w('three things',70,145,132,-20),w('physics simulation',70,1360,38,-20,color=GREY,bold='Medium')]
    for k,(r,nm,g,said,t) in enumerate((('opus56','Opus 5.6','hammer','a hammer',42.3),('opus55','Opus 5.5','stapler','a stapler',9.0),('sonnet56','Sonnet 5.6','answer','battery + padlock',15.0),('sonnet55','Sonnet 5.5','book','a book',3.6))):
        x,y=k%2,k//2; L.append(dict(id=r,show=[(0,g)],run=r,t=[(0,n,t,t)],cam=[(0,(50,.50,.18)),(n,(70,.48,.17))],side=1,at=(.5+x*.25,.25),row=(y*.5,.5),tint=hue(r)))
        W+=[w(nm,1318+x*640,26+y*720,54,-20,color=ink(r),bold='SemiBold'),w(said,1318+x*640,606+y*720,64,-20,width=620)]
    return dict(id='hook',n=n,layers=L,words=W)
def versus(id,n,sides):
    """Two models side by side. Top: the real closed box, doing that model's own moves. Bottom: its guess, on the same moves.
    sides: (run, name, clock, first guess, last guess, frame it changes, first words, last words, how sure)"""
    L=[]; W=[]
    for x,(r,nm,t,a,b,at,la,lb,sure) in enumerate(sides):
        c=dict(run=r,t=t,side=1,at=(x*.5,.5),tint=hue(r)); X=70+x*1280
        L+=[dict(c,id=r,show='real',cam=[(0,(63,.84,.28)),(n,(57,.78,.26))],row=(0,.5)),dict(c,id=r+'-guess',show=[(0,a),(at,b)],cam=[(0,(63,.47,.17,-.055,-.012)),(n,(57,.45,.16,-.055,-.012))],row=(.5,.5))]
        W+=[w(nm,X,44,76,4,color=ink(r),bold='SemiBold'),w(la,X,1200,92,8,at-6,cross=at-24),w(lb,X,1200,92,at+14),w(sure,X,1318,52,at+22,color=GREY,bold='Medium')]
    return dict(id=id,n=n,layers=L,words=W)
def title(text): return w(text,130,96,100,-20)
def graphs(id,kind,n,words): return dict(id=id,n=n,layers=[dict(id=kind,show='chart',kind=kind,at=(0,1))],words=words)
V2=[opener(),
    versus('new',180,[('opus56','Opus 5.6',[(0,68,4.0,7.0),(68,92,7.0,9.45),(92,164,39.3,42.3),(164,180,42.3,42.35)],'two','hammer',92,'two rollers?','one hammer','70% sure'),
                      ('sonnet56','Sonnet 5.6',[(0,68,9.5,12.5),(68,92,12.5,14.95),(92,164,15.0,18.0),(164,180,18.0,18.05)],'cans','answer',92,'two cans?','battery + padlock','25% and 18% sure')]),
    versus('old',150,[('opus55','Opus 5.5',[(0,54,26.0,29.0),(54,74,29.0,31.45),(74,138,31.5,34.5),(138,150,34.5,34.55)],'can','stapler',74,'a heavy can?','one stapler','25% sure, after 9 moves'),
                      ('sonnet55','Sonnet 5.5',[(0,54,.6,3.6),(54,74,3.6,6.05),(74,138,6.1,9.1),(138,150,9.1,9.15)],'block','book',74,'a block?','one book','20% sure, after 6 moves')]),
    dict(id='count',n=210,layers=[],dots=dict(a=14,each=38),words=[title('How many things did each one say?')]),
    graphs('tests','tests',150,[title('Guesses each one tested')]),
    graphs('named','named',180,[title('Things named right, out of 10'),w('4 boxes, one try each. This could be luck.',1280,1300,58,96,color=GREY,bold='Medium',align='centre')])]

VIDEOS={'1':('1-the-hammer',V1),'2':('2-opus-and-sonnet',V2)}
