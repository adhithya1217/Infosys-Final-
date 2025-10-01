// Mobile menu toggle
const btn = document.getElementById('mobileMenuBtn');
const menu = document.getElementById('mobileMenu');
if (btn && menu) {
  btn.addEventListener('click', () => menu.classList.toggle('hidden'));
}

// Smooth scroll for internal links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function (e) {
    const target = document.querySelector(this.getAttribute('href'))
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      if (!menu.classList.contains('hidden')) menu.classList.add('hidden');
    }
  });
});

// Video preview
const input = document.getElementById('videoInput');
const preview = document.getElementById('videoPreview');
if (input && preview) {
  input.addEventListener('change', () => {
    const file = input.files && input.files[0];
    if (!file) return;
    const url = URL.createObjectURL(file);
    preview.src = url;
    preview.classList.remove('hidden');
  });
}

// Process click (info only) and open Streamlit app
const processBtn = document.getElementById('processBtn');
const results = document.getElementById('resultsList');
const openStreamlitBtn = document.getElementById('openStreamlitBtn');
if (openStreamlitBtn) openStreamlitBtn.style.display = 'none';
if (processBtn && results && input) {
  processBtn.addEventListener('click', async () => {
    if (!input.files || !input.files[0]) {
      alert('Please select a video file first.');
      return;
    }
    const form = new FormData();
    form.append('file', input.files[0]);
    results.innerHTML = '<li>Uploading and processing… this may take a while.</li>';
    try {
      const resp = await fetch('http://localhost:8001/api/process', { method: 'POST', body: form });
      if (!resp.ok) throw new Error(await resp.text());
      const data = await resp.json();
      const video = document.createElement('video');
      video.controls = true;
      video.playsInline = true;
      video.className = 'mt-3 w-full rounded-lg border border-slate-200';
      video.src = data.video_url.startsWith('http') ? data.video_url : `http://localhost:8001${data.video_url}`;
      video.type = video.src.endsWith('.mp4') ? 'video/mp4' : 'video/avi';
      const audio = document.createElement('audio');
      audio.controls = true;
      audio.className = 'mt-2 w-full';
      audio.src = data.audio_url.startsWith('http') ? data.audio_url : `http://localhost:8001${data.audio_url}`;
      results.innerHTML = '';
      const li1 = document.createElement('li'); li1.appendChild(video);
      const li2 = document.createElement('li'); li2.appendChild(audio);
      results.appendChild(li1); results.appendChild(li2);
    } catch (err) {
      results.innerHTML = `<li class="text-red-600">Error: ${err}</li>`;
    }
  });
}

// Footer year
const year = document.getElementById('year');
if (year) year.textContent = String(new Date().getFullYear());

// Theme toggle (dark / light) with localStorage
const themeToggle = document.getElementById('themeToggle');
const root = document.documentElement;
const stored = localStorage.getItem('theme');
if (stored === 'dark' || (!stored && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
  root.classList.add('dark');
}
if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    const isDark = root.classList.toggle('dark');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
  });
}



