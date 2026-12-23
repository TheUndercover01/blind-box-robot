import re,base64,glob,os
s=open('index_v1.html').read(); i=s.index("const V=["); j=s.index("document.getElementById('v').innerHTML")
s=s[:i]+"""const V=[
['1. What Claude can use','0 to 11 seconds, full screen. One tool at a time.','row',[
 ['x_q','0 to 3 s','“No camera. How did Claude know?”','The question the video answers. It follows on from video 1.'],
 ['x_m','3 to 5.5 s','Tool 1: Move it','The robot tilts, turns and flips the box when Claude tells it to.'],
 ['x_f','5.5 to 8 s','Tool 2: Feel it','The 7 joints light up. Claude gets only the pull on each joint, as numbers.'],
 ['x_c','8 to 11 s','Tool 3: Copy it','Claude builds its own guess in a simulator, where it can test it.']]],
['2. How it uses them','11 to 25 seconds. Top is the real box, bottom is Claude’s copy. Both make the same move.','row five',[
 ['x_s1','11 to 14 s','TEST: a can','Both boxes tip onto their side together. The two lines show the pull on one joint.'],
 ['x_s2','14 to 17 s','TEST: a can. Wrong','The can rolls away and the lines split apart.','the real one hit the wall and stayed put.'],
 ['x_s3','17 to 20 s','TEST: add a handle','Same move again. Now the copy stays put too, and the lines meet.','something sticking out would stop it rolling.'],
 ['x_s4','20 to 22 s','GUESS: a mug. Correct','The black box turns clear and the real mug is inside.'],
 ['x_z','22 to 25 s','“What should we hide next?”','Sums it up in three words, then asks people to reply with an object.']]]];
"""+s[j:]
s=s.replace("V.map(([h,s,f])","V.map(([h,s,c,f])").replace('<div class="row">${f.map','<div class="${c}">${f.map')
s=s.replace("Claude’s picture only changes when it feels a reason to","Video 2: how does Claude know without looking?").replace('aspect-ratio:5/4','aspect-ratio:4/5').replace('minmax(min(100%,300px),1fr)','minmax(min(46%,250px),1fr)').replace('figure{margin:0}','.five{grid-template-columns:repeat(auto-fill,minmax(min(46%,210px),1fr))}figure{margin:0}',1)
h=s.index('<p class="lead"><span>Every change'); s=s[:h]+'<p class="lead"><span>One video, about 25 seconds. Video 1 shows that Claude can do it. Video 2 explains how: first the tools it has, then one real example of it using them.</span></p></header>'+s[s.index('</header>')+9:]
s=re.sub(r"document.getElementById\('rule'\).*?\n",'',s)
a=s.index('<p class="lead"><span>The robot’s moves'); b=s.index('</span></p></section>',a)
s=s[:a]+'<p class="lead"><span>The example is from the real mug run in simulation. Claude did test a plain can first, then added a handle. Its mismatch score over the seven moves so far dropped from 3.9 to 2.1, where 1.0 is a perfect match. The lines are the real readings on joint 7 for this one move, and the same joint on Claude’s copies. So the handle was a big improvement, not a perfect match. Claude really had eight commands. They are grouped here into three tools: move the box, read the pull on the joints, and build and test a copy. The eighth is handing in the answer.'+s[b:]
s=s.replace('<title>Blind robot video storyboard','<title>Video 2 storyboard')
s=re.sub(r'content="A storyboard for.*?">','content="A storyboard for a 25-second video that explains the three tools Claude has for a sealed box, then shows one real example of it testing a can, adding a handle and answering mug. Still pictures with on-screen words and timing. Dark page with orange shapes. Also: shot list, animatic plan.">',s)
u=[f for f in glob.glob('img/x_*.jpg')]; m=','.join(f'{os.path.basename(f)[:-4]}:"{base64.b64encode(open(f,"rb").read()).decode()}"' for f in u)
s=s.replace('<script>{\nconst fig','<script>{\nconst IM={'+m+'};\nconst fig').replace('src="img/${a}.jpg"','src="data:image/jpeg;base64,${IM[a]}"').replace(' loading="lazy"','')
os.makedirs('storyboard2',exist_ok=True); open('storyboard2/index.html','w').write(s)
