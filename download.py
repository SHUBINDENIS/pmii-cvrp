import concurrent.futures as cf,urllib.request,zipfile,io,pathlib
def get(i):
 u='https://galgos.inf.puc-rio.br/cvrplib/en/download/instance-set'+i
 z=__import__("py7zr").SevenZipFile(io.BytesIO(urllib.request.urlopen(u,timeout=40).read()))
 z.extractall('data')
list(cf.ThreadPoolExecutor(8).map(get,[p+str(i) for i in [9,10,11,12] for p in ['/','-bks/']]))
