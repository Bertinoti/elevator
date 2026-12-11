import React, { useEffect } from 'react';
import { createRoot } from 'react-dom/client';
import source from './walkthrough-source.html?raw';
import './guide.css';
function Guide() {
  useEffect(() => {
    const scripts = ['/static/js/i18n.js', '/static/js/walkthrough.js'];
    let index = 0;
    function next() { if (index === scripts.length) return; const script = document.createElement('script'); script.src = scripts[index++]; script.onload = next; document.body.appendChild(script); }
    next();
  }, []);
  const content = source.split('<body data-page-title="page_walkthrough">')[1].split('  <script src=')[0];
  return <div dangerouslySetInnerHTML={{__html: content.replaceAll("{{ url_for('index') }}", '/') }} />;
}
createRoot(document.getElementById('root')).render(<Guide/>);
