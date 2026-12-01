// Optional loopback host and relay to a SEASIDE-compatible music worker.
const http=require("node:http");
const fs=require("node:fs/promises");
const path=require("node:path");
const {Readable}=require("node:stream");
const base=process.env.OMARG_MUSIC_URL;
const port=Number(process.env.PORT||8787);
const files=new Set(["index.html","workstation-model.js","workstation-audio.js","desk.js","desk.css","forest.html","engine.js","studio.js","studio.css"]);
http.createServer(async(req,res)=>{
  function reply(code,body,type="application/json"){res.writeHead(code,{"Content-Type":type});res.end(body);}
  try {
    if(req.headers.host!=="localhost:"+port&&req.headers.host!=="127.0.0.1:"+port)return reply(403,"{}");
    const route=new URL(req.url,"http://localhost").pathname;
    if(route.startsWith("/worker/")){
      if(!base)return reply(503,JSON.stringify({error:"Set OMARG_MUSIC_URL and restart the Studio host."}));
      const target=route.slice(7);
      const post=req.method==="POST"&&target==="/v1/audio/music-generations";
      const get=req.method==="GET"&&(/^\/v1\/jobs\/[\w-]+(?:\/audio)?$/.test(target)||target==="/v1/models");
      if(!post&&!get)return reply(404,"{}");
      if(post&&req.headers.origin!=="http://"+req.headers.host)return reply(403,"{}");
      const headers={};
      if(process.env.OMARG_MUSIC_KEY)headers.Authorization="Bearer "+process.env.OMARG_MUSIC_KEY;
      let body;
      if(post){
        const chunks=[];let size=0;
        for await(const chunk of req){size+=chunk.length;if(size>65536)return reply(413,"{}");chunks.push(chunk);}
        body=Buffer.concat(chunks);headers["Content-Type"]="application/json";
      }
      const remote=await fetch(new URL(target,base),{method:req.method,headers,body,redirect:"error"});
      res.writeHead(remote.status,{"Content-Type":remote.headers.get("content-type")||"application/octet-stream","Cache-Control":"no-store"});
      if(remote.body)Readable.fromWeb(remote.body).on("error",()=>res.destroy()).pipe(res);else res.end();
      return;
    }
    const name=route==="/"?"index.html":route.slice(1);
    if(req.method!=="GET"||!files.has(name))return reply(404,"{}");
    reply(200,await fs.readFile(path.join(__dirname,name)),name.endsWith(".html")?"text/html; charset=utf-8":name.endsWith(".css")?"text/css":"text/javascript");
  } catch(error){if(!res.headersSent)reply(502,JSON.stringify({error:error.message}));else res.destroy();}
}).listen(port,"127.0.0.1",()=>console.log("OMARG Studio http://localhost:"+port));
