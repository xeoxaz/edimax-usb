"""Bounded host-owned bytecode storage; arithmetic is delegated to the adapter.

v1 preserves the legacy three-byte ADD8 program. No adapter SRAM is allocated.
"""
import hashlib,json,time,threading

class ProgramSession:
    def __init__(self,client,log):
        self.client=client;self.log=log;self.program=None;self.generation=0
        self.memory=bytearray(16);self.version=1;self.failed=False;self.owner=threading.get_ident()
    def _ready(self):
        if threading.get_ident()!=self.owner:raise RuntimeError('Session is confined to its creating thread')
        if self.failed:raise RuntimeError('Session failed; explicit new session required')
    def upload(self,program,version=1):
        self._ready()
        program=bytes(program)
        if version==1:
            if len(program)!=3 or program[0]!=1:raise ValueError('v1 requires exactly ADD8,a,b')
        elif version==2:
            if not 3<=len(program)<=48 or len(program)%3:raise ValueError('v2 length must be 1..16 three-byte instructions')
            for pc in range(0,len(program),3):
                op,a,b=program[pc:pc+3]
                if op not in range(1,9):raise ValueError('Unsupported opcode')
                if op!=1 and b:raise ValueError('Reserved byte must be zero')
                if op in (6,7) and a>=16:raise ValueError('Host memory index outside 0..15')
                if op==8 and (a or pc!=len(program)-3):raise ValueError('RETURN must be final with zero operands')
            if program[-3]!=8:raise ValueError('Missing final RETURN')
        else:raise ValueError('Unsupported bytecode version')
        generation=self.generation+1
        try:
            self.log.write(json.dumps({'event':'upload','time':time.time(),'generation':generation,'version':version,'program':program.hex(),'sha256':hashlib.sha256(program).hexdigest(),'storage':'host RAM'})+'\n');self.log.flush()
        except Exception:self.failed=True;raise
        self.program=program;self.version=version;self.generation=generation
        return self.generation
    def execute(self):
        self._ready()
        if self.program is None:raise RuntimeError('No program uploaded')
        acc=0;memory=bytearray(self.memory);steps=0
        try:
            for pc in range(0,len(self.program),3):
                opcode,a,b=self.program[pc:pc+3]
                if opcode==1:x,y=a,b
                elif opcode==2:x,y=a,0
                elif opcode in (3,4,5):x,y=acc,a
                elif opcode==6:x,y=acc,a
                elif opcode==7:x,y=memory[a],a
                else:x,y=acc,0
                acc=self.client.command(0x80|opcode,x,y);steps+=1
                if opcode==6:memory[a]=acc
                self.log.write(json.dumps({'event':'step','time':time.time(),'generation':self.generation,'pc':pc,'opcode':opcode,'wire_op':0x80|opcode,'a':x,'b':y,'result':acc})+'\n');self.log.flush()
            self.log.write(json.dumps({'event':'execution','time':time.time(),'generation':self.generation,'version':self.version,'program':self.program.hex(),'result':acc,'instructions':steps,'host_memory':memory.hex(),'execution':'device instruction steps; host program and state storage'})+'\n');self.log.flush()
            self.memory=memory
        except Exception:
            self.failed=True
            raise
        return acc
