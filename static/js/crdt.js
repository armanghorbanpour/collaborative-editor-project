/*
 * Tiny educational RGA-style sequence CRDT used by this local demo.
 * It is deliberately small and is NOT Yjs. Each inserted character has a stable
 * id and parent id; concurrent siblings are ordered deterministically by id.
 * For production-grade editing, replace this module with Yjs + a compatible
 * y-websocket provider.
 */
(function(global){
  const ROOT = "ROOT";
  class RGA {
    constructor(clientId){ this.clientId=clientId; this.clock=0; this.nodes=new Map(); this.pendingDeletes=new Set(); this.nodes.set(ROOT,{id:ROOT,parent:null,ch:"",deleted:true}); }
    makeId(){ this.clock++; return this.clientId+":"+String(this.clock).padStart(12,"0"); }
    ordered(includeDeleted=false){
      const children=new Map();
      for(const node of this.nodes.values()){
        if(node.id===ROOT) continue;
        const p=this.nodes.has(node.parent)?node.parent:ROOT;
        if(!children.has(p)) children.set(p,[]);
        children.get(p).push(node);
      }
      for(const arr of children.values()) arr.sort((a,b)=>a.id.localeCompare(b.id));
      const out=[];
      const walk=(id)=>{ for(const n of (children.get(id)||[])){ if(includeDeleted||!n.deleted) out.push(n); walk(n.id); } };
      walk(ROOT); return out;
    }
    text(){ return this.ordered(false).map(n=>n.ch).join(""); }
    visible(){ return this.ordered(false); }
    insert(index,text){
      const vis=this.visible(); let parent=index<=0?ROOT:(vis[Math.min(index,vis.length)-1]?.id||ROOT);
      const ops=[];
      for(const ch of text){ const id=this.makeId(); const node={id,parent,ch,deleted:false}; this.nodes.set(node.id,node); ops.push({kind:"ins",id:node.id,parent,ch}); parent=node.id; }
      return ops;
    }
    delete(index,count){
      const vis=this.visible().slice(index,index+count); const ops=[];
      for(const n of vis){ n.deleted=true; ops.push({kind:"del",id:n.id}); }
      return ops;
    }
    apply(op){
      if(!op||typeof op!=="object") return;
      if(op.kind==="ins" && typeof op.id==="string" && typeof op.parent==="string" && typeof op.ch==="string" && op.ch.length===1){
        if(!this.nodes.has(op.id)){ this.nodes.set(op.id,{id:op.id,parent:op.parent,ch:op.ch,deleted:this.pendingDeletes.has(op.id)}); this.pendingDeletes.delete(op.id); const m=op.id.match(/:(\d+)$/); if(m && op.id.startsWith(this.clientId+":")) this.clock=Math.max(this.clock,Number(m[1])); }
      } else if(op.kind==="del" && typeof op.id==="string"){
        const n=this.nodes.get(op.id); if(n) n.deleted=true; else this.pendingDeletes.add(op.id);
      }
    }
    load(ops){ for(const op of ops||[]) this.apply(op); }
    replaceAll(text){
      const ops=this.delete(0,this.visible().length);
      ops.push(...this.insert(0,text));
      return ops;
    }
  }
  global.LocalRGA=RGA;
})(window);
