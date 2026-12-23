import re,base64,glob,os
s=open('index_v1.html').read()
i=s.index("const V=["); j=s.index("document.getElementById('v').innerHTML")
s=s[:i]+"""const V=[
['1. The box','0 to 7 seconds, one unbroken shot.','row',[
 ['z40','0 to 2 s','All six objects on a table','The robot waits behind them, next to an empty box.'],
 ['z80','2 to 3 s','The mug hops into the box'],
 ['z118','3 to 4.5 s','The lid comes down','The question appears.'],
 ['z150','4.5 to 5.5 s','The box goes black','Now nobody can see in.'],
 ['z190','5.5 to 7 s','The robot takes the box']]],
['2. The guessing','7 to 23 seconds. The robot moves the real box on top. Below it, Claude’s shape slowly changes, and the big GUESS changes with it.','row three',[
 ['z265','7 to 10 s','GUESS: ?','A small tilt. A soft lump appears.','the arm feels extra weight, but no shape yet.'],
 ['z355','10 to 13 s','GUESS: a can?','The object leans on one wall, then another, and the lump is pressed into a cylinder.','each lean shows how far its weight is from that wall.'],
 ['z465','13 to 17 s','GUESS: a can? Wrong','The real box turns clear for the viewer. Claude’s can rolls away, but the real object stays put.','this is the moment that shows it isn’t a plain cylinder.'],
 ['z565','17 to 20 s','GUESS: a handle?','A handle slowly grows out of the side.','something has to be stopping the roll.'],
 ['z625','20 to 21.5 s','GUESS: a cup?','The solid shape hollows out.','the weight sits low, not in the middle.'],
 ['z675','21.5 to 23 s','GUESS: a mug. Correct','The black box turns clear, with the real mug inside.']]],
['3. The other five, fast, then the score','23 to 30 seconds. Claude’s shape melts from one object straight into the next, less than a second each.','row fast',[
 ['z704','23 s','Toy car','First try'],['z732','24 s','Hammer','First try'],['z758','25 s','Dumbbell','Second try'],['z786','26 s','Frying pan','Second try'],['z812','27 s','Goblet','Missed it, guessed “hourglass”'],['z885','27.5 to 30 s','5 out of 6. It never saw one.','Back to the table. A mark pops up over each object.']]]];
"""+s[j:]
s=s.replace("V.map(([h,s,f])","V.map(([h,s,c,f])").replace('<div class="row">${f.map','<div class="${c}">${f.map')
s=s.replace("figure{margin:0}",".fast{grid-template-columns:repeat(auto-fill,minmax(min(46%,170px),1fr));gap:20px 12px}.fast b{font-size:17px}figure{margin:0}")
s=s.replace("Claude’s picture only changes when it feels a reason to","One mug in full, then five more objects in six seconds")
s=s.replace("Every change now has the same three steps, in one continuous move with no jump cuts: the robot feels something, a short line says what that means, and the shape slowly reshapes itself. For example:","One video, about 25 seconds. The shape never jumps. Each change has the same three steps, in one continuous move:")
s=s.replace("The starting lump, the car without its wheels or roof, and the dumbbell’s plain cylinder are drawings of ours to show the steps in between.","The starting lump is our drawing, and so is the melting from one object to the next at the end.").replace("and each video will say so","and the video will say so")
s=re.sub(r'content="A storyboard for.*?">','content="A storyboard for one 25-second video in which a robot arm moves a sealed box and Claude works out that a mug is inside, followed by five more objects in a few seconds. Still pictures with on-screen words, timing, and the reason for each change. Dark page with orange shapes. Also: shot list, animatic plan.">',s)
s=s.replace('figure{margin:0}','.three{grid-template-columns:repeat(auto-fill,minmax(min(46%,300px),1fr))}figure{margin:0}',1).replace('aspect-ratio:5/4','aspect-ratio:4/5').replace('minmax(min(100%,300px),1fr)','minmax(min(46%,215px),1fr)').replace('One mug in full, then five more objects in six seconds','Six objects, one sealed box, one big guess')
h0=s.index('<p class="lead"><span>One video'); s=s[:h0]+'<p class="lead"><span>One video, about 30 seconds. These are rough test frames, so the picture quality is low for now.</span></p></header>'+s[s.index('</header>')+9:]
s=re.sub(r"document.getElementById\('rule'\).*?\n",'',s)
s=s.replace('The starting lump is our drawing, and so is the melting from one object to the next at the end.','The starting lump is our drawing, and so is the melting between shapes. The opening on the table is staged: in the real runs each object was tested on its own, already inside its box. “A can” is our word for the plain cylinder Claude tested.')
used=[f for f in glob.glob('img/*.jpg') if re.search(r"['\"]"+os.path.basename(f)[:-4]+r"['|]",s)]
m=','.join(f'{os.path.basename(f)[:-4]}:"{base64.b64encode(open(f,"rb").read()).decode()}"' for f in used)
s=s.replace('<script>{\nconst fig','<script>{\nconst IM={'+m+'};\nconst fig').replace('src="img/${a}.jpg"','src="data:image/jpeg;base64,${IM[a]}"').replace(' loading="lazy"','')
open('storyboard/index.html','w').write(s); print(len(used))
