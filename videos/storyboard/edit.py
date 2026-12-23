import re,base64,glob,os
s=open('index_v1.html').read()
i=s.index("const V=["); j=s.index("document.getElementById('v').innerHTML")
s=s[:i]+"""const V=[
['One object, start to finish','The mug, from 0 to 19 seconds. It is the easiest to recognise and has the clearest “aha” moment.','row',[
 ['m_open','0 to 2.5 s','“I hid an object in a box and asked Claude to guess what it is.”','We see a mug sliding around in a clear box.'],
 ['m_shut','2.5 to 4.5 s','“It can’t see inside. It can only move the box and feel what happens.”','The box turns black.'],
 ['m_cloud','4.5 to 7 s','“It weighs about 550 g.”','The arm tips the box a little. A soft lump appears and sinks to the floor of the box.','the arm feels the extra weight, but nothing about the shape yet.'],
 ['m_cyl','7 to 10 s','“It’s about 6 cm wide and 6 cm tall.”','The arm leans the object on one wall, then another. Each touch presses the lump flat on that side, until it is a short cylinder.','where the weight comes to rest shows how far it is from each wall.'],
 [['m_real|The real one stays put','m_roll|Claude’s cylinder rolls away'],'10 to 13.5 s','“A plain cylinder would roll away. This didn’t.”','Both boxes turn at the same time, side by side. The two don’t match, and that is the turning point of the video.'],
 ['m_handle','13.5 to 15.5 s','“So something must be sticking out.”','A handle slowly grows out of the side.','with a handle added, Claude’s version behaves much more like the real one.'],
 ['m_mug','15.5 to 17 s','“The weight sits low. It’s probably hollow, like a cup.”','The top opens up and the inside empties out.','a solid cylinder would have its weight in the middle.'],
 ['m_end','17 to 19 s','“Claude’s guess: a mug. Correct, first try.”','The black box clears, and the real mug and Claude’s mug end up side by side.']]],
['Then the other five, fast','The last 6 seconds, from 19 to 25. “It works on other objects too.” Claude’s orange shape melts from one object into the next, less than a second each, and the real one lands beside it.','row fast',[
 ['c_end','19 to 19.8 s','Toy car','First try'],['h_end','19.8 to 20.6 s','Hammer','First try'],['d_end','20.6 to 21.4 s','Dumbbell','Second try'],['p_end','21.4 to 22.2 s','Frying pan','Second try'],['g_end','22.2 to 23 s','Goblet','Missed it, three times'],
 ['all','23 to 25 s','“5 out of 6. It never saw one.”','All six line up and hold.']]]];
"""+s[j:]
s=s.replace("V.map(([h,s,f])","V.map(([h,s,c,f])").replace('<div class="row">${f.map','<div class="${c}">${f.map')
s=s.replace("figure{margin:0}",".fast{grid-template-columns:repeat(auto-fill,minmax(min(46%,170px),1fr));gap:20px 12px}.fast b{font-size:17px}figure{margin:0}")
s=s.replace("Claude’s picture only changes when it feels a reason to","One mug in full, then five more objects in six seconds")
s=s.replace("Every change now has the same three steps, in one continuous move with no jump cuts: the robot feels something, a short line says what that means, and the shape slowly reshapes itself. For example:","One video, about 25 seconds. The shape never jumps. Each change has the same three steps, in one continuous move:")
s=s.replace("The starting lump, the car without its wheels or roof, and the dumbbell’s plain cylinder are drawings of ours to show the steps in between.","The starting lump is our drawing, and so is the melting from one object to the next at the end.").replace("and each video will say so","and the video will say so")
s=re.sub(r'content="A storyboard for.*?">','content="A storyboard for one 25-second video in which a robot arm moves a sealed box and Claude works out that a mug is inside, followed by five more objects in a few seconds. Still pictures with on-screen words, timing, and the reason for each change. Dark page with orange shapes. Also: shot list, animatic plan.">',s)
open('index.html','w').write(s)
used=[f for f in glob.glob('img/*.jpg') if re.search(r"['\"]"+os.path.basename(f)[:-4]+r"['|]",s)]
m=','.join(f'{os.path.basename(f)[:-4]}:"{base64.b64encode(open(f,"rb").read()).decode()}"' for f in used)
s=s.replace('<script>{\nconst fig','<script>{\nconst IM={'+m+'};\nconst fig').replace('src="img/${a}.jpg"','src="data:image/jpeg;base64,${IM[a]}"').replace(' loading="lazy"','')
open('storyboard/index.html','w').write(s); print(len(used))
