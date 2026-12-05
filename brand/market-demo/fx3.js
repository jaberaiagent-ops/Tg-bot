(function(){
// robot avatar
function av(){const a=document.querySelector("#login .av");if(!a||a.dataset.r||typeof ME==="undefined"||!ME)return;a.dataset.r=1;a.innerHTML=CARDS.fighter(ME.name).svg;a.classList.add("bot")}
new MutationObserver(av).observe(document.getElementById("login"),{childList:true,subtree:true});av();
// scroll reveal
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}}),{rootMargin:"0px 0px -8% 0px"});
function scan(){document.querySelectorAll(".tile:not(.rv),.rb:not(.rv),.login:not(.rv),.hero:not(.rv),.tool:not(.rv),tbody tr:not(.rv)").forEach((el,i)=>{el.classList.add("rv");el.style.setProperty("--d",(i%2)*.08+"s");io.observe(el)})}
new MutationObserver(scan).observe(document.body,{childList:true,subtree:true});scan();
})();
