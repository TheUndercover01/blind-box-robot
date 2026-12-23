import sys,glob; from PIL import Image
for nm in sys.argv[2:]:
    pass
R=[sorted(glob.glob(f'prev/{nm}/*.png')) for nm in sys.argv[2:]]; w,h=Image.open(R[0][0]).size; S=Image.new('RGB',(w*max(map(len,R)),h*len(R)))
for j,r in enumerate(R):
    for i,f in enumerate(r): S.paste(Image.open(f),(i*w,j*h))
S.save(sys.argv[1])
