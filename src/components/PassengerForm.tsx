"use client";

import { useState } from "react";
import { LEGAL } from "@/lib/legal";
import { PASSENGER_LIST_ENDPOINT, PASSENGER_ROLES, PRIVACY_POLICY_URL, RECAPTCHA_SITE_KEY } from "@/lib/site";

interface Grecaptcha {
  ready(callback: () => void): void;
  execute(siteKey: string, options: { action: string }): Promise<string>;
}

declare global {
  interface Window {
    grecaptcha?: Grecaptcha;
    gtag?: (...args: unknown[]) => void;
  }
}

/**
 * reCAPTCHA is loaded only when someone submits the form, so visitors who never
 * sign up never contact Google for it.
 */
function loadRecaptcha(): Promise<Grecaptcha> {
  return new Promise((resolve, reject) => {
    const ready = () => window.grecaptcha!.ready(() => resolve(window.grecaptcha!));
    if (window.grecaptcha) return ready();
    const script = document.createElement("script");
    script.src = `https://www.google.com/recaptcha/api.js?render=${RECAPTCHA_SITE_KEY}`;
    script.async = true;
    script.onload = ready;
    script.onerror = () => reject(new Error("reCAPTCHA did not load"));
    document.head.appendChild(script);
  });
}

type Status = "idle" | "sending" | "done" | "error";

export default function PassengerForm() {
  const [status, setStatus] = useState<Status>("idle");

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setStatus("sending");
    try {
      const grecaptcha = await loadRecaptcha();
      const recaptchaToken = await grecaptcha.execute(RECAPTCHA_SITE_KEY, { action: "passenger_list" });
      const response = await fetch(PASSENGER_LIST_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: data.get("email"),
          role: data.get("role") || undefined,
          betaInterest: data.get("beta") === "on",
          usesKubernetes: data.get("kubernetes") === "on",
          consent: data.get("consent") === "on",
          recaptchaToken,
        }),
      });
      if (!response.ok) throw new Error(`Sign-up failed: ${response.status}`);
      // A no-op until the visitor accepts measurement: gtag.js is not loaded before that.
      window.gtag?.("event", "sign_up", { method: "passenger_list" });
      setStatus("done");
    } catch {
      setStatus("error");
    }
  }

  if (status === "done") {
    return (
      <div role="status" className="brass-border rounded-lg bg-sky-deep/60 p-6">
        <p className="font-display text-2xl brass-text">You&apos;re on the manifest.</p>
        <p className="mt-3 text-ink">
          Welcome aboard. We&apos;ll write when the private beta opens and on the day the airship lands, and that&apos;s
          about it. Until then, the journey goes on in the episodes.
        </p>
      </div>
    );
  }

  const field = "mt-2 w-full rounded-md border border-brass/40 bg-sky-deep/60 px-4 py-2.5 text-cream focus:border-brass focus:outline-none";
  return (
    <form onSubmit={onSubmit} className="space-y-5">
      <div>
        <label htmlFor="email" className="text-cream font-semibold">Email</label>
        <input id="email" name="email" type="email" required autoComplete="email" maxLength={320} className={field} />
      </div>
      <div>
        <label htmlFor="role" className="text-cream font-semibold">
          What do you do? <span className="font-normal text-ink">(optional)</span>
        </label>
        <select id="role" name="role" defaultValue="" className={field}>
          <option value="">Choose one</option>
          {PASSENGER_ROLES.map((role) => (
            <option key={role} value={role}>{role}</option>
          ))}
        </select>
      </div>
      <label className="flex gap-3 text-ink">
        <input name="kubernetes" type="checkbox" className="mt-1 accent-brass" />
        <span>My team runs Kubernetes today. It isn&apos;t required: Opsburg also deploys to virtual machines, and this tells us which setup to prepare.</span>
      </label>
      <label className="flex gap-3 text-ink">
        <input name="beta" type="checkbox" className="mt-1 accent-brass" />
        <span>
          I&apos;d like to fly ahead with the Friends &amp; Family beta: early access for a few teams, in exchange for honest
          feedback.
        </span>
      </label>
      <label className="flex gap-3 text-ink">
        <input name="consent" type="checkbox" required className="mt-1 accent-brass" />
        <span>Email me about Opsburg&apos;s launch and the beta. I can unsubscribe at any time.</span>
      </label>
      <button
        type="submit"
        disabled={status === "sending"}
        className="inline-flex items-center px-6 py-3 rounded-md font-semibold brass-button hover:brightness-110 disabled:opacity-60"
      >
        {status === "sending" ? "Boarding" : "Board the airship"}
      </button>
      {status === "error" && (
        <p role="alert" className="text-copper">
          The airship didn&apos;t take your ticket. Please try again in a minute, or write to{" "}
          <a href={`mailto:${LEGAL.email}`} className="underline">{LEGAL.email}</a>.
        </p>
      )}
      <div className="text-xs text-ink/80 space-y-2 pt-2">
        <p>
          We use your email, and your answers if you give them, only to tell you when Opsburg opens and, if you ask, to consider
          you for the beta. The legal basis is your consent. The list is kept on Brevo, in the EU. We keep your data until
          you unsubscribe, with the link in every email, or ask us to delete it. You can also ask to see or correct it, and
          you can complain to your data protection authority. Controller: {LEGAL.controller},{" "}
          <a href={`mailto:${LEGAL.email}`} className="underline">{LEGAL.email}</a>. More in the{" "}
          <a href={PRIVACY_POLICY_URL} className="underline">privacy policy</a>.
        </p>
        <p>
          This form is protected by reCAPTCHA, which Google runs on your device to tell people from bots, in our legitimate
          interest of keeping the list free of spam. The Google{" "}
          <a href="https://policies.google.com/privacy" className="underline">Privacy Policy</a> and{" "}
          <a href="https://policies.google.com/terms" className="underline">Terms of Service</a> apply.
        </p>
      </div>
    </form>
  );
}
