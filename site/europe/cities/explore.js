/* city pages: the poster link becomes the embedded map in place (the region page with ?embed) */
document.querySelectorAll('.xpgo').forEach(a=>a.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey||e.button)return;e.preventDefault();
 const f=document.createElement('iframe');f.className='xpf';f.src=a.dataset.src;f.title=a.dataset.title;f.allow='fullscreen';
 const fig=a.closest('figure');a.replaceWith(f);if(fig)fig.classList.add('live');f.focus()}));
