/* Quick password screen for the Helmet Designer and the to-do page. It keeps casual visitors out; it is not real security (this site and its code are public).
   To change the password, replace K with the SHA-256 of the new one in lower case. */
(function(){
  var K='115584860cd5620e40fd03402e771e185a3f789038d1f70c9d651ee60580c3bb',S='designerGate';
  try{if(localStorage.getItem(S)===K)return;}catch(e){}
  var d=document,g=d.createElement('div');g.id='gate';
  g.style.cssText='position:fixed;inset:0;z-index:2147483647;background:#fff;color:#14181f;display:flex;align-items:center;justify-content:center;padding:20px;font:16px/1.4 system-ui,sans-serif';
  g.innerHTML='<form style="width:100%;max-width:300px;display:flex;flex-direction:column;gap:10px"><label for="gate-in" style="font-size:20px;font-weight:700">Password</label><input id="gate-in" type="text" autocomplete="off" autocapitalize="none" autocorrect="off" spellcheck="false" style="font-size:18px;padding:10px 12px;border:1.5px solid #14181f;border-radius:10px;background:#fff;color:#14181f"><button type="submit" style="font-size:17px;font-weight:600;padding:11px;border:0;border-radius:10px;background:#1d6fd8;color:#fff">Open</button><p role="alert" style="margin:0;min-height:22px;color:#b3261e"></p><a href="'+(/todo\.html/.test(location.pathname)?'./':'../')+'" style="color:#1d5fb8">Back</a></form>';
  d.documentElement.appendChild(g);
  var lock=function(){if(d.body&&g.isConnected)d.body.inert=true;};lock();d.addEventListener('DOMContentLoaded',lock);
  var i=g.querySelector('input'),m=g.querySelector('p');setTimeout(function(){i.focus();},60);
  g.addEventListener('keydown',function(e){e.stopPropagation();});
  g.querySelector('form').addEventListener('submit',function(e){e.preventDefault();
    crypto.subtle.digest('SHA-256',new TextEncoder().encode(i.value.trim().toLowerCase())).then(function(b){
      var h=Array.from(new Uint8Array(b)).map(function(x){return x.toString(16).padStart(2,'0');}).join('');
      if(h!==K){m.textContent='That is not it. Try again.';i.select();return;}
      try{localStorage.setItem(S,K);}catch(x){}
      g.remove();if(d.body)d.body.inert=false;window.dispatchEvent(new Event('resize'));
    });});
})();
