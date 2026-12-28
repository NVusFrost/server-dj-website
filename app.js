'use strict';
const commands = [
 ['!join','Join your current voice channel.','Playback'],
 ['!play <query>','Start or queue authorized audio by search or supported link.','Playback'],
 ['!search <query>','Find and select an audio result.','Playback'],
 ['!pause','Pause the current track.','Playback'],
 ['!resume','Resume paused playback.','Playback'],
 ['!skip','Skip to the next track.','Playback'],
 ['!leave','Disconnect the bot from voice.','Playback'],
 ['!player','Show the interactive now-playing panel.','Playback'],
 ['!nowplaying','Display the current playback and controls.','Playback'],
 ['!seek <position>','Jump to a position within the current track.','Playback'],
 ['!restart','Restart the current track.','Playback'],
 ['!stopandclear','Stop playback and clear the queue.','Playback'],
 ['!queue','Show upcoming tracks.','Queue'],
 ['!playnext <query>','Place a track next in the queue.','Queue'],
 ['!move <old> <new>','Move an item between queue positions.','Queue'],
 ['!jump <position>','Jump to a queued track.','Queue'],
 ['!remove <position>','Remove a track from the queue.','Queue'],
 ['!shuffle','Shuffle upcoming tracks.','Queue'],
 ['!clearqueue','Clear queued tracks.','Queue'],
 ['!loop <off|song|queue>','Choose a repeat mode.','Queue'],
 ['!playlist list','List your saved playlists.','Playlists'],
 ['!playlist save <name>','Save the current playlist by name.','Playlists'],
 ['!playlist load <name>','Load a saved playlist.','Playlists'],
 ['!playlist show <name>','View a playlist and its songs.','Playlists'],
 ['!playlist delete <name>','Delete one of your saved playlists.','Playlists'],
 ['!playlist add <name> <query>','Add an audio item to a playlist.','Playlists'],
 ['!playlist remove <name> <position>','Remove an item from a saved playlist.','Playlists'],
 ['!playlist share <name>','Create a sharing code for a saved playlist.','Playlists'],
 ['!playlist copy <code> <name>','Copy a shared playlist into your collection.','Playlists'],
 ['!volume <0–100>','Adjust playback volume.','Sound'],
 ['!bassboost <level>','Adjust bass boost.','Sound'],
 ['!eq <preset>','Select an equalizer preset.','Sound'],
 ['!normalize <mode>','Change volume normalization.','Sound'],
 ['!speed <value>','Change playback speed.','Sound'],
 ['!effects','View audio effects.','Sound'],
 ['!recent','View recently played items.','History'],
 ['!stats','View listening statistics.','History'],
 ['!top','View top listening activity.','History'],
 ['!history','Explore playback history.','History'],
 ['!help','View the bot help and command guide.','Utility'],
 ['!ping','Check bot response latency.','Utility']
];
const categories=['All','Playback','Queue','Playlists','Sound','History','Utility'];
let category='All',expanded=false, toastTimer;
const byId=id=>document.getElementById(id);
const search=byId('command-search'), list=byId('command-list'), filterZone=byId('filters'), count=byId('command-count'), more=byId('show-more');
function toast(message){const t=byId('toast');t.textContent=message;t.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.classList.remove('show'),2500)}
async function copyCommand(command){
 try{await navigator.clipboard.writeText(command);toast('Command copied');}
 catch{const selection=window.prompt('Copy this command:',command);if(selection!==null)toast('Command ready to copy');}
}
function render(){
 const q=search.value.trim().toLowerCase();
 const results=commands.filter(c=>(category==='All'||c[2]===category)&&c.join(' ').toLowerCase().includes(q));
 const limit=expanded||q||category!=='All'?results.length:8;
 list.replaceChildren();
 if(!results.length){const empty=document.createElement('p');empty.className='empty';empty.textContent='No commands match your search. Try another term.';list.append(empty);}
 results.slice(0,limit).forEach(c=>{
  const row=document.createElement('div');row.className='command-row';
  const code=document.createElement('code');code.textContent=c[0];
  const desc=document.createElement('p');desc.textContent=c[1];
  const copy=document.createElement('button');copy.type='button';copy.className='copy-btn';copy.textContent='Copy';copy.setAttribute('aria-label','Copy '+c[0]);copy.addEventListener('click',()=>copyCommand(c[0]));
  row.append(code,desc,copy);list.append(row);
 });
 count.textContent=results.length===0?'No results':`Showing ${Math.min(limit,results.length)} of ${results.length} commands`;
 more.hidden=q!==''||category!=='All'||results.length<=8;
 more.textContent=expanded?'Show fewer commands':'Show all commands';
}
categories.forEach(cat=>{const b=document.createElement('button');b.type='button';b.className='filter';b.textContent=cat;b.setAttribute('aria-pressed',String(cat===category));b.addEventListener('click',()=>{category=cat;expanded=false;for(const btn of filterZone.children)btn.setAttribute('aria-pressed',String(btn.textContent===cat));render();});filterZone.append(b)});
search.addEventListener('input',render);more.addEventListener('click',()=>{expanded=!expanded;render()});render();
const menu=document.querySelector('.menu-toggle'),nav=byId('nav-links');
menu.addEventListener('click',()=>{const active=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(active))});
nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{nav.classList.remove('open');menu.setAttribute('aria-expanded','false')}));
