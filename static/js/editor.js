const cfg = window.COLLAB_CONFIG;
const connectionEl = document.getElementById("connection-status");
const syncEl = document.getElementById("sync-status");
const editorEl = document.getElementById("editor");
const fileList = document.getElementById("project-file-list");
const csrfToken = document.querySelector('#csrf-form [name=csrfmiddlewaretoken]')?.value || "";
const languageSelect = document.getElementById("language-select");

function setConnection(state, label) {
  connectionEl.className = `connection ${state}`;
  connectionEl.textContent = label;
}
function cookie(name) {
  return document.cookie.split("; ").find(row => row.startsWith(name + "="))?.split("=")[1] || "";
}
function fileUrl(template, fileId) { return template.replace("/0/", `/${fileId}/`); }

async function start() {
  try {
    editorEl.setAttribute("dir", "ltr");
    editorEl.style.direction = "ltr";
    editorEl.style.textAlign = "left";
    await loadMonaco(cfg.monacoBase);
    const Y = await import(cfg.collabBundle);
    const files = cfg.files || [];
    if (!files.length) throw new Error("No project files found");
    const monacoEditor = monaco.editor.create(editorEl, {
      value: "", language: "javascript", theme: "vs-dark", automaticLayout: true,
      minimap: { enabled: false }, fontSize: 14, tabSize: 2,
      scrollBeyondLastLine: false, wordWrap: "on", renderWhitespace: "selection",
      scrollbar: { verticalScrollbarSize: 10, horizontalScrollbarSize: 10 }
    });
    requestAnimationFrame(() => monacoEditor.layout());
    let active = null;
    let switchToken = 0;

    async function openFile(file) {
      const token = ++switchToken;
      if (active) {
        // Flush the previous file before switching, so a fast click cannot lose the last edits.
        try {
          await fetch(fileUrl(cfg.urls.saveFileTemplate, active.file.id), {
            method:"POST", headers:{"X-CSRFToken":csrfToken},
            body:new URLSearchParams({content:active.text.toString(),csrfmiddlewaretoken:csrfToken})
          });
        } catch (e) { console.warn("Could not flush previous file", e); }
        active.stopped = true;
        clearTimeout(active.reconnectTimer);
        clearTimeout(active.saveTimer);
        active.binding?.destroy();
        active.model?.dispose();
        active.doc.destroy();
        if (active.socket && active.socket.readyState <= WebSocket.OPEN) active.socket.close();
      }
      const doc = new Y.Doc();
      const text = doc.getText("source");
      const settings = doc.getMap("settings");
      if (!file.has_updates && file.content) text.insert(0, file.content);
      const model = monaco.editor.createModel("", "javascript");
      monacoEditor.setModel(model);
      const binding = new Y.MonacoBinding(text, model, new Set([monacoEditor]));
      const state = active = {file, doc, text, settings, model, binding, socket:null, stopped:false};
      const initialLanguage = settings.get("language") || languageForPath(file.path);
      languageSelect.value = initialLanguage;
      await loadMonacoLanguage(initialLanguage).catch(()=>{});
      if (token !== switchToken) return;
      monaco.editor.setModelLanguage(model, initialLanguage);

      function saveContent() {
        clearTimeout(state.saveTimer);
        state.saveTimer = setTimeout(async () => {
          const body = new URLSearchParams({content:text.toString(), csrfmiddlewaretoken:csrfToken});
          try {
            await fetch(fileUrl(cfg.urls.saveFileTemplate, file.id), {
              method:"POST", headers:{"X-CSRFToken":csrfToken,"Content-Type":"application/x-www-form-urlencoded"}, body
            });
          } catch (e) { console.warn("File save failed", e); }
        }, 350);
      }
      function connect() {
        if (state.stopped || token !== switchToken) return;
        const scheme = location.protocol === "https:" ? "wss:" : "ws:";
        const url = `${scheme}//${location.host}${cfg.websocketTemplate.replace("/0/", `/${file.id}/`)}`;
        const socket = state.socket = new WebSocket(url);
        socket.binaryType = "arraybuffer";
        socket.onopen = () => {
          if (active !== state) return;
          setConnection("connected", "متصل");
          syncEl.textContent = `در حال ویرایش ${file.path}`;
          socket.send(Y.encodeStateAsUpdate(doc));
        };
        socket.onmessage = event => {
          if (typeof event.data !== "string") Y.applyUpdate(doc, new Uint8Array(event.data), socket);
        };
        socket.onerror = () => socket.close();
        socket.onclose = event => {
          if (active !== state || state.stopped) return;
          if (event.code === 4403) {
            state.stopped = true;
            setConnection("disconnected", "دسترسی شما به این اتاق لغو شد");
            syncEl.textContent = "مدیر اتاق دسترسی شما را لغو کرده است.";
            return;
          }
          setConnection("disconnected", "ارتباط قطع شد؛ تلاش مجدد…");
          state.reconnectTimer = setTimeout(connect, 1200);
        };
      }
      doc.on("update", (update, origin) => {
        if (origin !== state.socket && state.socket?.readyState === WebSocket.OPEN) state.socket.send(update);
        saveContent();
      });
      connect();
      languageSelect.onchange = () => {
        if (active !== state) return;
        const lang = languageSelect.value;
        settings.set("language", lang);
        monaco.editor.setModelLanguage(model, lang);
      };
      document.querySelectorAll(".project-file-item").forEach(el => el.classList.toggle("active", Number(el.dataset.fileId) === Number(file.id)));
      syncEl.textContent = `فایل ${file.path} انتخاب شد`;
    }

    function languageForPath(path) {
      const ext = path.split(".").pop().toLowerCase();
      const map = {js:"javascript",mjs:"javascript",py:"python",ts:"typescript",tsx:"typescript",html:"html",htm:"html",css:"css",java:"java",cpp:"cpp",h:"cpp",cs:"csharp",go:"go",rs:"rust",php:"php",rb:"ruby",sql:"sql",sh:"shell",yml:"yaml",yaml:"yaml",md:"markdown",xml:"xml"};
      return map[ext] || "javascript";
    }
    fileList?.addEventListener("click", e => {
      const item = e.target.closest(".project-file-item");
      if (item) {
        const file = files.find(f => Number(f.id) === Number(item.dataset.fileId));
        if (file) openFile(file);
      }
      const del = e.target.closest(".file-delete");
      if (del) deleteFile(del);
      const rename = e.target.closest(".file-rename");
      if (rename) renameFile(rename);
    });
    async function deleteFile(button) {
      if (!confirm("این فایل حذف شود؟")) return;
      const id = button.dataset.fileId;
      const response = await fetch(fileUrl(cfg.urls.deleteFileTemplate,id), {method:"POST",headers:{"X-CSRFToken":csrfToken},body:new URLSearchParams({csrfmiddlewaretoken:csrfToken})});
      const data = await response.json();
      if (!response.ok) return alert(data.error || "خطا در حذف فایل");
      const index = files.findIndex(f=>Number(f.id)===Number(id));
      files.splice(index,1);
      button.closest("li").remove();
      if (active?.file.id == id) await openFile(files[0]);
    }
    async function renameFile(button) {
      const item = button.closest("li");
      const file = files.find(f=>Number(f.id)===Number(item.dataset.fileId));
      const path = prompt("نام جدید فایل:",file.path);
      if (!path || path===file.path) return;
      const response=await fetch(fileUrl(cfg.urls.renameFileTemplate,file.id),{method:"POST",headers:{"X-CSRFToken":csrfToken},body:new URLSearchParams({path,csrfmiddlewaretoken:csrfToken})});
      const data=await response.json(); if(!response.ok)return alert(data.error||"خطا");
      file.path=data.path; item.querySelector(".file-name").textContent=data.path;
      if(active?.file.id===file.id) syncEl.textContent=`در حال ویرایش ${file.path}`;
    }
    document.getElementById("new-file-form")?.addEventListener("submit",async e=>{
      e.preventDefault(); const form=e.currentTarget;
      const response=await fetch(cfg.urls.createFile,{method:"POST",headers:{"X-CSRFToken":csrfToken},body:new URLSearchParams({path:form.path.value,csrfmiddlewaretoken:csrfToken})});
      const data=await response.json(); if(!response.ok)return alert(data.error||"خطا در ساخت فایل");
      if(!data.created)return alert("این فایل از قبل وجود دارد.");
      const file={id:data.id,path:data.path,content:""}; files.push(file);
      const li=document.createElement("li");li.className="project-file-item";li.dataset.fileId=file.id;
      const name=document.createElement("button");name.type="button";name.className="file-name";name.textContent=file.path;li.append(name);
      const dl=document.createElement("a");dl.className="file-download";dl.textContent="↓";dl.href=fileUrl(cfg.urls.downloadFileTemplate,file.id);li.append(dl);
      if(cfg.isOwner){const ren=document.createElement("button");ren.type="button";ren.className="file-rename";ren.dataset.fileId=file.id;ren.textContent="✎";li.append(ren);const del=document.createElement("button");del.type="button";del.className="file-delete";del.dataset.fileId=file.id;del.textContent="×";li.append(del);}
      fileList.append(li); form.reset(); await openFile(file);
    });
    document.getElementById("download-current-file")?.addEventListener("click",async()=>{
      if(!active)return;
      const body=new URLSearchParams({content:active.text.toString(),csrfmiddlewaretoken:csrfToken});
      await fetch(fileUrl(cfg.urls.saveFileTemplate,active.file.id),{method:"POST",headers:{"X-CSRFToken":csrfToken},body});
      location.href=fileUrl(cfg.urls.downloadFileTemplate,active.file.id);
    });
    fileList?.addEventListener("click",async e=>{
      const link=e.target.closest(".file-download");if(!link)return;
      const li=link.closest("li"),id=li?.dataset.fileId;
      if(active && Number(active.file.id)===Number(id)){
        e.preventDefault();
        const body=new URLSearchParams({content:active.text.toString(),csrfmiddlewaretoken:csrfToken});
        await fetch(fileUrl(cfg.urls.saveFileTemplate,id),{method:"POST",headers:{"X-CSRFToken":csrfToken},body});
        location.href=link.href;
      }
    });
    await openFile(files[0]);
    window.addEventListener("beforeunload",()=>{
      if(active){active.stopped=true;clearTimeout(active.reconnectTimer);clearTimeout(active.saveTimer);active.binding.destroy();active.model?.dispose();active.doc.destroy();active.socket?.close();}
      monacoEditor.dispose();
    },{once:true});
  } catch(error) {
    console.error(error); setConnection("disconnected","ویرایشگر بارگذاری نشد");
    syncEl.textContent="خطا در آماده‌سازی Monaco یا Yjs";
  }
}

const languageLoaders = new Map();
function loadMonacoLanguage(languageId) {
  if(languageLoaders.has(languageId)) return languageLoaders.get(languageId);
  const modulePath=`vs/basic-languages/${languageId}/${languageId}`;
  const promise=new Promise((resolve,reject)=>window.require([modulePath],module=>{
    try{
      if(!module?.language) throw new Error(`Invalid Monaco language module: ${modulePath}`);
      if(!monaco.languages.getLanguages().some(item=>item.id===languageId))monaco.languages.register({id:languageId});
      if(module.conf)monaco.languages.setLanguageConfiguration(languageId,module.conf);
      monaco.languages.setMonarchTokensProvider(languageId,module.language);resolve();
    }catch(e){reject(e);}
  },reject));
  languageLoaders.set(languageId,promise);promise.catch(()=>languageLoaders.delete(languageId));return promise;
}
function loadMonaco(basePath) {
  return new Promise((resolve,reject)=>{
    if(window.monaco)return resolve();
    const loader=document.createElement("script");loader.src=`${basePath}/loader.js`;
    loader.onload=()=>{window.require.config({paths:{vs:basePath}});window.require(["vs/editor/editor.main"],resolve,reject);};
    loader.onerror=()=>reject(new Error("Monaco loader.js not found"));document.head.appendChild(loader);
  });
}
start();
