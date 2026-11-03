import zipfile,sys
zf=zipfile.ZipFile(sys.argv[1]); out=sys.argv[2]
m=[x for x in zf.namelist() if x.lower().endswith(('.musicxml','.xml','.mxl'))]
for x in m: zf.extract(x,out)
print(len(m),'extracted')
