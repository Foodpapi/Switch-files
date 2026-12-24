import pickle, struct, sys
sys.path.insert(0,'.')
stubs = pickle.load(open('plt_stubs.pkl','rb'))
print(type(stubs), len(stubs))
if isinstance(stubs, dict):
    for k,v in list(stubs.items())[:10]:
        print(hex(k) if isinstance(k,int) else k, v)
