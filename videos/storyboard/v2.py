import re,base64,glob,os
s=open('index_v1.html').read(); i=s.index("const V=["); j=s.index("document.getElementById('v').innerHTML")
s=s[:i]+"""const V=[
['1. The viewer plays','0 to 10 seconds, full screen. The box stays shut, so the viewer has the same problem as Claude.','row',[
 ['y_a','0 to 2 s','“Your turn. What’s in the box?”','The robot holds up the black box and gives it a little shake.'],
 ['y_b','2 to 5 s','Clue 1','A tiny tilt sideways. A glowing dot shows where the weight is, and it shoots across the box.'],
 ['y_c','5 to 8 s','Clue 2','A bigger tilt forward. This time the dot stays put, then finally slips.'],
 ['y_d','8 to 10 s','“Your guess?”','The robot stops. 3, 2, 1. This is where people pause and guess.']]],
['2. Claude answers, then asks you','10 to 20 seconds. The same split screen as video 1.','row five',[
 ['y_s1','10 to 12 s','GUESS: a block?','A flat block forms.','the weight sits very low.'],
 ['y_s2','12 to 14 s','GUESS: wheels?','Both clues replay quickly, and four wheels grow out of the block.','it rolls one way and grips the other.'],
 ['y_s3','14 to 15.5 s','GUESS: a toy car?','The box flips over and a cabin grows on top.','upside down, it rests on something tall.'],
 ['y_s4','15.5 to 17 s','GUESS: a toy car. Correct','The black box turns clear and the real car is inside.'],
 ['y_z','17 to 20 s','“Did you beat Claude?”','The real car rolls in next to Claude’s. It ends on a question, so people reply with their own guess.']]]];
"""+s[j:]
s=s.replace("V.map(([h,s,f])","V.map(([h,s,c,f])").replace('<div class="row">${f.map','<div class="${c}">${f.map')
s=s.replace("Claude’s picture only changes when it feels a reason to","Video 2: can you guess it before Claude?").replace('aspect-ratio:5/4','aspect-ratio:4/5').replace('minmax(min(100%,300px),1fr)','minmax(min(46%,250px),1fr)').replace('figure{margin:0}','.five{grid-template-columns:repeat(auto-fill,minmax(min(46%,210px),1fr))}figure{margin:0}',1)
h=s.index('<p class="lead"><span>Every change'); s=s[:h]+'<p class="lead"><span>One video, about 20 seconds. Video 1 shows Claude guessing. In video 2 the viewer gets the same clues first and has to guess too.</span></p></header>'+s[s.index('</header>')+9:]
s=re.sub(r"document.getElementById\('rule'\).*?\n",'',s)
a=s.index('<p class="lead"><span>The robot’s moves'); b=s.index('</span></p></section>',a)
s=s[:a]+'<p class="lead"><span>The moves, the clues, the weights and Claude’s final car come from the real run in simulation. The glowing dot is drawn for the viewer from the car’s true position. Claude only got the strain in the robot’s arm, and worked out roughly where the weight was from that. The clues are shown in a different order from the run, and slowed down. The block and the car without a roof are drawings of the steps in between. One caveat for the post: when Claude is given no clues at all, it says “car” first 6 times out of 8, so the rolling is the real evidence, not the name.'+s[b:]
s=s.replace('<title>Blind robot video storyboard','<title>Video 2 storyboard')
s=re.sub(r'content="A storyboard for.*?">','content="A storyboard for a 20-second video in which the viewer sees a robot tilt a sealed box, gets two clues, and guesses the object before Claude does. Still pictures with on-screen words and timing. Dark page with orange shapes. Also: shot list, animatic plan.">',s)
u=[f for f in glob.glob('img/y_*.jpg')]; m=','.join(f'{os.path.basename(f)[:-4]}:"{base64.b64encode(open(f,"rb").read()).decode()}"' for f in u)
s=s.replace('<script>{\nconst fig','<script>{\nconst IM={'+m+'};\nconst fig').replace('src="img/${a}.jpg"','src="data:image/jpeg;base64,${IM[a]}"').replace(' loading="lazy"','')
os.makedirs('storyboard2',exist_ok=True); open('storyboard2/index.html','w').write(s)
