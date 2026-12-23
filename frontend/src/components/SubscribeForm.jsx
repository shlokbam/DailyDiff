import { useState } from 'react';
import { requestLink } from '../lib/api';
import { nextEdition } from '../lib/text';

export default function SubscribeForm({ leaving, onSwitch }) {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const submit = async (event) => {
    event.preventDefault();
    const address = email.trim();
    if (!/^\S+@\S+\.\S+$/.test(address)) {
      setMessage({ ok: false, text: 'Enter a full email address, like name@example.com.' });
      return;
    }
    setBusy(true);
    setMessage(null);
    const slow = setTimeout(() => setMessage({ ok: true, text: 'The server is waking up. This can take up to a minute.' }), 3500);
    const result = await requestLink(leaving ? 'unsubscribe' : 'subscribe', address);
    clearTimeout(slow);
    setBusy(false);
    setMessage(result);
    if (result.ok) setEmail('');
  };
  const change = () => {
    setMessage(null);
    onSwitch(!leaving);
  };

  return (
    <>
      <h2>{leaving ? 'Unsubscribe' : 'Get the next one by email'}</h2>
      <p>
        {leaving
          ? 'Enter your email and we’ll send you a link to unsubscribe.'
          : `Up to five stories, about three minutes, every Monday, Wednesday and Friday morning. Next edition: ${nextEdition()}, 9:00 IST.`}
      </p>
      <form className="sub" onSubmit={submit} noValidate>
        <input id="email" type="email" autoComplete="email" placeholder="name@example.com" aria-label="Email address" value={email} onChange={(event) => setEmail(event.target.value)} />
        <button className="btn" type="submit" disabled={busy}>{busy ? 'Sending…' : leaving ? 'Email me the link' : 'Subscribe'}</button>
        <div role="status">{message && <p className={`msg ${message.ok ? 'ok' : 'bad'}`}>{message.text}</p>}</div>
      </form>
      <p className="foot"><button className="link" type="button" onClick={change} disabled={busy}>{leaving ? 'Subscribe instead' : 'Unsubscribe'}</button></p>
    </>
  );
}
