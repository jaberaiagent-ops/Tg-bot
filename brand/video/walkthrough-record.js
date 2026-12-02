const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const ctx=await b.newContext({viewport:{width:1600,height:900},deviceScaleFactor:1,recordVideo:{dir:process.argv[2],size:{width:1600,height:900}},permissions:['clipboard-read','clipboard-write']});
const p=await ctx.newPage();const t0=Date.now();await p.goto('file:///home/user/Tg-bot/site/index.html');
await p.addStyleTag({content:'body::before{display:none!important}.demo{display:none}html{zoom:1.22}'});
await p.addScriptTag({path:'/home/user/Tg-bot/brand/video/walkthrough-overlay.js'});const off=(Date.now()-t0)/1000;
await p.waitForTimeout(32500);await ctx.close();await b.close();console.log('overlay_offset',off.toFixed(2));})();
