import { LockKeyhole,Eye } from 'lucide-react';
import { templateCatalog } from '../templateCatalog.js';
import {useEffect,useRef,useState} from 'react';
import ResumePreview from './ResumePreview.jsx';
import {templateSample} from '../templateSample.js';
function Thumbnail({model}){
  const ref=useRef(null);
  const [visible,setVisible]=useState(false),[scale,setScale]=useState(.16);
  useEffect(()=>{
    const resize=new ResizeObserver(entries=>setScale(entries[0].contentRect.width/794));resize.observe(ref.current);
    const observer=new IntersectionObserver(entries=>{if(entries.some(entry=>entry.isIntersecting)){setVisible(true);observer.disconnect();}},{rootMargin:'200px'});observer.observe(ref.current);
    return()=>{resize.disconnect();observer.disconnect();};
  },[]);
  return <span className="rc-template-thumbnail" ref={ref} aria-hidden="true">{visible?<span className="rc-thumbnail-canvas" style={{transform:`scale(${scale})`}}><ResumePreview data={templateSample} template={model}/></span>:<span className="rc-thumbnail-placeholder">Loading preview…</span>}</span>;
}
export default function TemplateGallery({template,onSelect,onPlans}){
  return <section className="rc-preview-intro" aria-label="Resume template previews"><div className="rc-preview-access"><span className="rc-tag"><Eye size={14}/> Free template previews</span><h1>See your next resume before choosing a plan.</h1><p>Browse all 50 designs and tap any card to see the full sample resume. No account or payment is needed to preview. Choose Basic or Pro when you’re ready to edit, save and download.</p><button className="rc-button" onClick={onPlans}><LockKeyhole size={16}/> Ready to create? View plans</button><p className="rc-fine">Basic ₹199 · Pro ₹499 · All 50 templates included in both plans.</p></div><div className="rc-section-heading"><h2>50 resume templates</h2><span>Tap a design for a full preview</span></div><div className="rc-template-gallery">{templateCatalog.map(item=><button key={item.id} className={`rc-template-model ${template===item.id?'active':''}`} aria-label={`Preview ${item.name} template`} aria-pressed={template===item.id} onClick={()=>onSelect(item.id)}><Thumbnail model={item.id}/><strong>{item.name}</strong><small><Eye size={12}/> View full preview</small></button>)}</div></section>;
}
