exec(open("/home/user/sim/b2/patch.py").read().split('sub("truthd.py"')[0])
sub("truthd.py",[
('''    else: R,q=r.uniform(.013,.02)''','''    elif kind=="T": a,b,h=r.uniform(.03,.04),r.uniform(.014,.022),r.uniform(.007,.011); g=[("box",(a,h,h),(0,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(0,b+h,0),(0,0,0),8*b*h*h)]; z=h
    elif kind=="brick": a,b,h=r.uniform(.03,.04),r.uniform(.016,.022),r.uniform(.009,.013); g=[("box",(a,b,h),(0,0,0),(0,0,0),8*a*b*h)]; z=h
    elif kind=="tripod":   # three arms of different length from one corner, not flat, with a ball on the longest
        h,R=r.uniform(.006,.008),r.uniform(.012,.015); a,b,q=r.uniform(.025,.03),r.uniform(.016,.022),r.uniform(.012,.018); z=R
        g=[("box",(a,h,h),(a,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(0,b,0),(0,0,0),8*b*h*h),("box",(h,h,q),(0,0,q),(0,0,0),8*q*h*h),("sphere",(R,),(2*a,0,0),(0,0,0),4.19*R**3)]
    else: R,q=r.uniform(.013,.02)'''),
('{z+.001:.4f}" euler="0 0 {r','{z+c[2]+.001:.4f}" euler="0 0 {r'),
("def __init__(s,xml,sd,k)","def __init__(s,xml,sd,kinds,k)"),('kinds=["L","dumbbell","can"]; r.shuffle(kinds)','kinds=kinds.split(","); r.shuffle(kinds)'),
("PORT ATTEMPTS_PER_BOX","PORT KIND,KIND,... ATTEMPTS_PER_BOX"),("*map(int,sys.argv[4:5])","sys.argv[4],int(sys.argv[5])")])
sub("start.sh",[(" 8741 $2 "," 8741 $2 $3 "),("STATE_DIR N_BALL N_PENDULUM ATTEMPTS_PER_BOX","STATE_DIR KIND,KIND,... ATTEMPTS_PER_BOX")])
