'use strict';
for (const form of document.querySelectorAll('form[data-ajax]')) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (form.dataset.confirm && !window.confirm(form.dataset.confirm)) return;
    const box = form.querySelector('.form-error') || document.querySelector('#global-error');
    const button = event.submitter || form.querySelector('button[type=submit],button:not([type])');
    if (form.dataset.pending === '1') return;
    const body = new FormData(form);
    form.dataset.pending = '1'; if (button) {button.disabled = true; button.setAttribute('aria-busy','true');}
    box.hidden = true;
    try {
      const response = await fetch(location.href, {method:'POST', body, headers:{Accept:'application/json'}, credentials:'same-origin'});
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.mensaje || 'No se pudo completar la solicitud.');
      if (typeof result.redirect !== 'string' || !result.redirect.startsWith('index.php')) throw new Error('Respuesta inesperada.');
      sessionStorage.setItem('campus-toast', result.mensaje || 'Cambios guardados.');
      location.assign(result.redirect);
    } catch (error) {
      box.textContent = error instanceof SyntaxError ? 'Respuesta inesperada del servidor. Comprueba la conexión y vuelve a intentarlo.' : (error instanceof TypeError ? 'No se pudo contactar al servidor. Consulta el listado antes de volver a enviar.' : error.message);
      box.hidden = false; box.scrollIntoView({block:'nearest'});
    } finally {form.dataset.pending = '0';if(button){button.disabled=false;button.removeAttribute('aria-busy');}}
  });
}
const toast=sessionStorage.getItem('campus-toast');if(toast){sessionStorage.removeItem('campus-toast');const div=document.createElement('div');div.className='aviso exito';div.setAttribute('role','status');div.textContent=toast;document.querySelector('#main').prepend(div);}
for(const button of document.querySelectorAll('[data-password]'))button.addEventListener('click',()=>{const input=button.previousElementSibling;input.type=input.type==='password'?'text':'password';button.textContent=input.type==='password'?'Mostrar':'Ocultar';});
const cat=document.querySelector('#categoria'),sub=document.querySelector('#subcategoria');
if(cat&&sub){const local=[...sub.options].slice(1).map(o=>({id:o.value,nombre:o.textContent,cat:o.dataset.cat}));let seq=0;
 const render=(items,selected='')=>{sub.replaceChildren(new Option('Sin subcategoría',''));for(const item of items)sub.add(new Option(item.nombre,item.id,false,String(item.id)===selected));};
 render(local.filter(x=>x.cat===cat.value),sub.value);
 cat.addEventListener('change',async()=>{const current=++seq;const value=cat.value;render(local.filter(x=>x.cat===value));if(!value)return;try{const response=await fetch('index.php?p=api_subcategorias&categoria='+encodeURIComponent(value),{headers:{Accept:'application/json'}});const result=await response.json();if(current===seq&&response.ok&&result.ok)render(result.datos,sub.value);}catch{ /* catálogo local disponible; el servidor valida la relación al guardar */ }});
}
const file=document.querySelector('[data-preview]'),preview=document.querySelector('#preview');let blobUrl;
if(file&&preview)file.addEventListener('change',()=>{if(blobUrl)URL.revokeObjectURL(blobUrl);preview.hidden=true;const f=file.files[0];file.setCustomValidity('');if(!f)return;if(!['image/jpeg','image/png'].includes(f.type)||f.size>4*1024*1024){file.setCustomValidity('Selecciona JPG o PNG de hasta 4 MB.');file.reportValidity();return;}blobUrl=URL.createObjectURL(f);preview.src=blobUrl;preview.hidden=false;});
