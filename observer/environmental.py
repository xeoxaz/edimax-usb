"""Fixed-horizon forecasts for observed WLAN association and signal quality."""
from forecasting import BinaryForecast

class EnvironmentalLearner:
    WINDOW=BinaryForecast.WINDOW
    TARGETS=('association','signal_quality')
    def __init__(self,db):
        self.db=db
        self.models={target:BinaryForecast(db,target) for target in self.TARGETS}
        self.summary={}

    @property
    def pending(self):
        return {target:model.pending for target,model in self.models.items() if model.pending}

    @property
    def states(self):
        return {target:{'revision':model.revision,'transitions':list(model.transitions)}
                for target,model in self.models.items()}
    def invalidate(self,target):
        self.models[target].invalidate()
        self.summary.pop(target,None)
    def observe(self,target,stamp,value):
        if target not in self.TARGETS: raise ValueError('Unknown target')
        result=self.models[target].observe(stamp,value)
        if result is None:
            self.summary.pop(target,None)
        else:
            self.summary[target]=result
        return result

def network_targets(values):
    if values.get('network_validity')!='valid': return {'association':None,'signal_quality':None}
    state=values.get('state','').lower()
    association={'connected':1,'disconnected':0}.get(state)
    signal=None
    if association==1:
        raw=values.get('signal')
        try:
            if isinstance(raw,str) and raw.strip().endswith('%'):
                quality=int(raw.strip()[:-1])
                if 0<=quality<=100: signal=int(quality>=50)
        except ValueError: pass
    return {'association':association,'signal_quality':signal}
