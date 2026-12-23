exec(open("/home/user/sim/b2/patch.py").read().split('sub("truthd.py"')[0])
sub("truthd.py",[
('a,b,h=r.uniform(.03,.04),r.uniform(.016,.026),r.uniform(.008,.012)','a,b,h=r.uniform(.034,.042),r.uniform(.02,.028),r.uniform(.010,.013)'),
('R,q,d=r.uniform(.018,.024),r.uniform(.010,.015),r.uniform(.024,.032)','R,q,d=r.uniform(.020,.025),r.uniform(.012,.017),r.uniform(.026,.032)'),
('a,b,h=r.uniform(.03,.04),r.uniform(.014,.022),r.uniform(.007,.011)','a,b,h=r.uniform(.034,.042),r.uniform(.018,.026),r.uniform(.010,.013)'),
('a,b,h=r.uniform(.03,.04),r.uniform(.016,.022),r.uniform(.009,.013)','a,b,h=r.uniform(.032,.042),r.uniform(.017,.023),r.uniform(.010,.014)'),
('h,R=r.uniform(.006,.008),r.uniform(.012,.015); a,b,q=r.uniform(.025,.03),r.uniform(.016,.022),r.uniform(.012,.018)','h,R=r.uniform(.009,.011),r.uniform(.016,.019); a,b,q=r.uniform(.028,.033),r.uniform(.02,.026),r.uniform(.016,.021)'),
('R,q=r.uniform(.013,.02),r.uniform(.024,.034)','R,q=r.uniform(.016,.021),r.uniform(.028,.036)'),
('M=r.uniform(.7,1.4)','M=v*r.uniform(7000,9000)   # steel to brass; B03 used an impossible density\n   '),
])
