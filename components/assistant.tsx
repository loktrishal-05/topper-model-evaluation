'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ChatCircleDots, Microphone, PaperPlaneRight, SpeakerHigh, Stop, X, Trash, PlayCircle } from '@phosphor-icons/react';
import { useI18n, speechLanguages, LanguageSwitcher } from './localization';
import type { Locale } from './localization';

type Message = { role: 'user' | 'assistant'; content: string; language: Locale; sources?: { title: string; url: string }[] };
export function Assistant() {
  const { locale, t } = useI18n();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [notice, setNotice] = useState('');
  const [available, setAvailable] = useState<boolean | null>(null);
  const controller = useRef<AbortController | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const cancelledRecording = useRef(false);
  const recordTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const panel = useRef<HTMLElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const log = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
    window.speechSynthesis?.getVoices();
    fetch('/api/assistant/status').then(response => response.json()).then(data => setAvailable(data.available)).catch(() => setAvailable(false));
  }, [open]);
  useEffect(() => { log.current?.scrollTo({ top: log.current.scrollHeight, behavior: 'instant' }); }, [messages]);
  const stopAudio = () => { window.speechSynthesis?.cancel(); setSpeaking(false); };
  const close = () => {
    controller.current?.abort(); cancelledRecording.current = true;
    if (recordTimer.current) clearTimeout(recordTimer.current);
    if (recorder.current?.state === 'recording') recorder.current.stop();
    stopAudio(); setRecording(false); setBusy(false); setOpen(false); launcher.current?.focus();
  };
  useEffect(() => () => {
    controller.current?.abort(); cancelledRecording.current = true;
    if (recordTimer.current) clearTimeout(recordTimer.current);
    if (recorder.current?.state === 'recording') recorder.current.stop();
    window.speechSynthesis?.cancel();
  }, []);
  const send = async (text: string) => {
    if (!text.trim() || busy || recording) return;
    stopAudio(); setNotice(''); setBusy(true); setInput('');
    const language = locale;
    const history: Message[] = [...messages.filter(message => message.content), { role: 'user' as const, content: text.trim().slice(0, 2000), language }].slice(-7);
    setMessages([...history, { role: 'assistant', content: '', language }]);
    const abort = new AbortController(); controller.current = abort;
    try {
      const response = await fetch('/api/assistant/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ language, messages: history.map(({ role, content }) => ({ role, content: content.slice(0, 2000) })) }), signal: abort.signal });
      if (!response.ok) { const error = await response.json().catch(() => ({})); throw new Error(typeof error.detail === 'string' ? error.detail : 'The assistant is unavailable. Please try again later.'); }
      if (!response.body) throw new Error('The assistant is unavailable. Please try again later.');
      const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = '';
      while (true) {
        const { done, value } = await reader.read(); if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let boundary;
        while ((boundary = buffer.indexOf('\n\n')) >= 0) {
          const block = buffer.slice(0, boundary); buffer = buffer.slice(boundary + 2);
          if (!block.startsWith('data: ')) continue;
          const event = JSON.parse(block.slice(6));
          if (event.error) throw new Error(event.error);
          setMessages(current => current.map((message, index) => index === current.length - 1 ? { ...message, content: message.content + (event.delta || ''), sources: event.sources || message.sources } : message));
        }
      }
    } catch (error) {
      if (!abort.signal.aborted) setNotice(t((error as Error).message));
    } finally { setBusy(false); controller.current = null; }
  };
  const speak = (message: Message) => {
    stopAudio(); setNotice('');
    const synthesis = window.speechSynthesis;
    if (!synthesis) { setNotice(t('Speech playback is unavailable on this device.')); return; }
    const voice = synthesis.getVoices().find(voice => voice.lang.toLowerCase().split('-')[0] === message.language);
    if (!voice) { setNotice(t('No voice for this language is installed. The written reply is available; install a matching device voice to hear it.')); return; }
    const utterance = new SpeechSynthesisUtterance(message.content); utterance.lang = speechLanguages[message.language]; utterance.voice = voice;
    utterance.onend = () => setSpeaking(false); utterance.onerror = () => { setSpeaking(false); setNotice(t('Speech playback is unavailable on this device.')); };
    setSpeaking(true); synthesis.speak(utterance);
  };
  const record = async () => {
    if (recording) { recorder.current?.stop(); return; }
    if (busy) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { setNotice(t('Microphone recording is unavailable. Please type your message.')); return; }
    stopAudio(); setNotice('');
    cancelledRecording.current = false; setBusy(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (cancelledRecording.current) { stream.getTracks().forEach(track => track.stop()); return; }
      const type = ['audio/webm', 'audio/mp4', 'audio/ogg'].find(type => MediaRecorder.isTypeSupported(type));
      if (!type) { stream.getTracks().forEach(track => track.stop()); setNotice(t('Microphone recording is unavailable. Please type your message.')); return; }
      const capture = new MediaRecorder(stream, { mimeType: type }); recorder.current = capture; const chunks: BlobPart[] = []; const language = locale;
      capture.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      capture.onstop = async () => {
        stream.getTracks().forEach(track => track.stop()); setRecording(false); if (recordTimer.current) clearTimeout(recordTimer.current);
        if (cancelledRecording.current) return;
        setBusy(true); const form = new FormData(); form.append('file', new Blob(chunks, { type }), 'recording.' + type.split('/')[1]); form.append('language', language);
        const abort = new AbortController(); controller.current = abort;
        try {
          const response = await fetch('/api/assistant/transcribe', { method: 'POST', body: form, signal: abort.signal });
          const data = await response.json(); if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Voice transcription is unavailable. Please try typing instead.');
          setInput(data.text); inputRef.current?.focus();
        } catch (error) { if (!abort.signal.aborted) setNotice(t((error as Error).message)); }
        finally { setBusy(false); controller.current = null; }
      };
      capture.start(); setRecording(true); recordTimer.current = setTimeout(() => { if (capture.state === 'recording') capture.stop(); }, 60000);
    } catch { setNotice(t('Microphone access was denied. You can still type your message.')); }
    finally { setBusy(false); }
  };
  return <>
    <button ref={launcher} className="assistant-launcher" aria-label={t('Open TOPPER assistant')} aria-expanded={open} aria-controls="topper-assistant" onClick={() => setOpen(true)}><ChatCircleDots size={23} /><span>{t('Ask TOPPER')}</span></button>
    {open && <section ref={panel} id="topper-assistant" className="assistant-panel" role="dialog" aria-label={t('TOPPER assistant')} onKeyDown={event => { if (event.key === 'Escape') close(); if (event.key === 'Tab') { const nodes = panel.current?.querySelectorAll<HTMLElement>('button:not(:disabled), textarea:not(:disabled), select:not(:disabled), a[href]'); if (!nodes?.length) return; const first = nodes[0], last = nodes[nodes.length - 1]; if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); } else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); } } }}>
      <header><div><strong>{t('TOPPER assistant')}</strong><small>{t('A guide to defensible decisions')}</small></div><button className="icon-button" aria-label={t('Clear conversation')} onClick={() => { controller.current?.abort(); stopAudio(); setMessages([]); setNotice(''); }} disabled={busy || recording}><Trash size={19} /></button><button className="icon-button" aria-label={t('Close assistant')} onClick={close}><X size={21} /></button></header>
      <p className="assistant-privacy">{t('Messages and microphone recordings are sent to Groq. Private workspace evidence is not shared automatically.')}</p>
      <div className="assistant-language"><LanguageSwitcher /></div>
      <div className="assistant-log" ref={log} role="log" aria-live="polite" aria-relevant="additions text" aria-busy={busy}>
        {!messages.length && <div className="assistant-welcome"><h3>{t('What would you like to understand?')}</h3><p>{t('Ask about benchmarks, blinded review or release reports in any supported language.')}</p><button onClick={() => void send(t('How do I create my first comparison?'))} disabled={busy || available === false}>{t('How do I create my first comparison?')}</button><Link href="/guide"><PlayCircle size={19} />{t('Watch the guide')}</Link></div>}
        {messages.map((message, index) => <article key={index} className={'assistant-message ' + message.role} lang={message.language}><small>{t(message.role === 'user' ? 'You' : 'TOPPER assistant')}</small><p>{message.content || t('Thinkingâ€¦')}</p>{message.role === 'assistant' && message.content && !busy && <button className="text-button" onClick={() => speak(message)} aria-label={t('Read reply aloud')}><SpeakerHigh size={17} />{t('Listen')}</button>}{message.sources?.map(source => <Link className="assistant-source" key={source.url} href={source.url}>{t('Source')}: {t(source.title)}</Link>)}</article>)}
      </div>
      {(notice || available === false) && <p role="alert" className="assistant-notice">{notice || t('The assistant is unavailable. Please try again later.')}</p>}
      {speaking && <button className="text-button assistant-stop" onClick={stopAudio}><Stop size={16} />{t('Stop speaking')}</button>}
      <form onSubmit={event => { event.preventDefault(); void send(input); }}><label className="sr-only" htmlFor="assistant-input">{t('Message')}</label><textarea ref={inputRef} id="assistant-input" value={input} onChange={event => setInput(event.target.value)} maxLength={2000} rows={2} placeholder={t('Ask a questionâ€¦')} disabled={busy || recording} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void send(input); } }} /><div className="assistant-actions"><span>{recording ? t('Recordingâ€¦ Stop to transcribe.') : t('Reply language follows your language selection.')}</span><button type="button" className={'icon-button ' + (recording ? 'recording' : '')} aria-label={t(recording ? 'Stop recording' : 'Record a message')} aria-pressed={recording} disabled={busy || available === false} onClick={() => void record()}>{recording ? <Stop size={20} /> : <Microphone size={20} />}</button><button className="icon-button send" type="submit" aria-label={t('Send message')} disabled={busy || recording || !input.trim() || available === false}><PaperPlaneRight size={20} /></button></div></form>
    </section>}
  </>;
}
