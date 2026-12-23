import os; os.environ["MUJOCO_GL"]="egl"
import numpy as np,mujoco,re; from objects import *; from PIL import Image,ImageDraw,ImageFont
def shot(xml,az=-55,el=-28,dist=.26,W=900,H=720):
    body=xml.replace("<content>","").replace("</content>",""); m=mujoco.MjModel.from_xml_string(f'''<mujoco><compiler angle="degree" eulerseq="xyz"/><visual><global offwidth="{W}" offheight="{H}"/><quality shadowsize="8192" offsamples="8"/><headlight ambient=".5 .5 .5" diffuse=".25 .25 .25" specular="0 0 0"/></visual>
    <asset><texture type="skybox" builtin="flat" rgb1=".95 .95 .96" rgb2=".95 .95 .96" width="64" height="64"/></asset><worldbody><light pos=".15 -.25 .5" dir="-.3 .5 -1" diffuse=".45 .45 .45" castshadow="true" cutoff="80" exponent="1"/><geom type="plane" size="1 1 .01" rgba=".93 .93 .94 1"/>{body}</worldbody></mujoco>''')
    d=mujoco.MjData(m); mujoco.mj_forward(m,d); r=mujoco.Renderer(m,H,W); c=mujoco.MjvCamera(); c.azimuth,c.elevation,c.distance=az,el,dist; c.lookat[:]=[d.subtree_com[1][0],d.subtree_com[1][1],.022]; r.update_scene(d,c); return Image.fromarray(r.render())
if __name__=="__main__":
    S=Image.new("RGB",(1500,860),"white"); f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",26) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") else ImageFont.load_default(26)
    for i,k in enumerate(OB):
        x=re.sub(r'<body pos="[^"]+" euler="0 0 [\d.]+"','<body pos="0 0 0.001" euler="0 0 25"',content(k,np.random.default_rng(0),True),count=1); im=shot(x).resize((500,400)); S.paste(im,(500*(i%3),430*(i//3)))
        ImageDraw.Draw(S).text((500*(i%3)+20,430*(i//3)+392),{"car":"toy car","pan":"frying pan"}.get(k,k),fill="black",font=f)
    S.save("objects.png")
