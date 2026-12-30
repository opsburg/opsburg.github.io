export const SITE_NAME = "Opsburg";
export const SITE_URL = "https://opsburg.dev";
export const GITHUB_URL = "https://github.com/opsburg";
export const X_HANDLE = "@opsburg";

/**
 * Where the journey of Hollis and Pip goes out, one episode a day: the calls to
 * action on the site send people here, Instagram first because that is where the
 * Reels are.
 */
export const FOLLOW_LINKS = [
  { label: "Instagram", href: "https://www.instagram.com/opsburg/" },
  { label: "X", href: "https://x.com/opsburg" },
  { label: "Bluesky", href: "https://bsky.app/profile/opsburg.bsky.social" },
  { label: "Threads", href: "https://www.threads.com/@opsburg" },
] as const;

/** Opsburg's own accounts, in the footer and in the Organization's sameAs. */
export const SOCIAL_LINKS = [{ label: "GitHub", href: GITHUB_URL }, ...FOLLOW_LINKS] as const;

/**
 * Google Analytics 4 measurement ID. The same property the old
 * mfe-orchestrator.dev site reported into: that domain now redirects here, so
 * Opsburg continues its history instead of starting from zero.
 */
export const GA_MEASUREMENT_ID = "G-SX41W7EVTN";

/**
 * iubenda (account info@opsburg.dev, site 4764007): the privacy and cookie
 * policies live there, and its widget shows the cookie banner, keeps the
 * consent and blocks Google Analytics until the visitor accepts it.
 */
export const IUBENDA_WIDGET_URL = "https://embeds.iubenda.com/widgets/cae3fc59-4aa1-481a-a751-a3587fe7c616.js";
export const PRIVACY_POLICY_URL = "https://www.iubenda.com/privacy-policy/20257126";
export const COOKIE_POLICY_URL = "https://www.iubenda.com/privacy-policy/20257126/cookie-policy";

/**
 * The passenger list: the pre-launch sign-up. The form posts to the backoffice,
 * which checks the reCAPTCHA token and adds the contact to the Brevo list.
 */
export const PASSENGER_LIST_ENDPOINT = "https://backoffice.opsburg.dev/api/waiting-list";
/**
 * reCAPTCHA v3 site key for opsburg.dev, inlined at build time from the env var
 * (the RECAPTCHA_SITE_KEY repository variable in CI). Its secret is
 * RECAPTCHA_SECRET_KEY on the backoffice.
 */
export const RECAPTCHA_SITE_KEY = process.env.NEXT_PUBLIC_RECAPTCHA_SITE_KEY ?? "";
/** What a passenger does, saved as their job title in Brevo. */
export const PASSENGER_ROLES = [
  "DevOps or SRE",
  "Platform engineer",
  "Engineering lead or CTO",
  "Security",
  "Developer",
  "Building tools with AI",
  "Something else",
] as const;

export const TAGLINE = "Keep your cloud up and running. Play it like a city.";
export const DESCRIPTION =
  "Opsburg builds and ships your apps and AI agents, from the repository to your own servers or your Kubernetes. Running them is designed as a game: every service is a building, every deploy an airship, every incident a storm. Your team keeps the city flying, and your cloud stays up.";

/** What the platform does, before any game. */
export const PLATFORM = [
  {
    name: "Build",
    real: "Apps from templates, changed by asking",
    text: "Describe what you need and the AI plans the parts. Opsburg creates each repository on GitHub or GitLab from a template, ours or your own, build pipeline included. To change the code, you ask. An agent works on its own branch, and a person applies the proposal.",
  },
  {
    name: "Ship",
    real: "To your servers or your Kubernetes",
    text: "A tag builds the image and registers the version. One click deploys it: to virtual machines with Docker, or to Kubernetes through GitOps and Argo CD. One environment after the other, with rollback.",
  },
  {
    name: "Run",
    real: "Versions, logs, agents that propose",
    text: "See which version runs in each environment, with deploy health and searchable logs on Kubernetes. AI agents are designed to run on a schedule and propose their changes as pull requests. Still on the workbench: agents that read the logs, and incidents that arrive as storms.",
  },
  {
    name: "Your rules",
    real: "Roles, your AI models, your servers",
    text: "People sign in with GitHub, Google or Microsoft, and roles decide who builds and who deploys to production. You choose the AI models and set a monthly limit for each person. Opsburg is designed to be self-hosted and to work with your AI client through MCP.",
  },
] as const;

/** What each piece of the city stands for in the real world. */
export const CITY = [
  { building: "Clocktower", real: "Control plane", text: "The heart of the city. It keeps every gear in time." },
  { building: "Boiler House", real: "Compute node", text: "Burns coal, makes steam. More boilers, more capacity." },
  { building: "Factory", real: "Service", text: "Where the actual work gets done, one assembly line per app." },
  { building: "Vault", real: "Database", text: "Thick walls, heavy doors. Every environment gets its own, created on the database servers you connected." },
  { building: "Telegraph", real: "Message queue and logs", text: "Messages hop from tower to tower, and every one leaves a line on the tape." },
  { building: "Observatory", real: "Monitoring", text: "Watches the sky: which version runs where, and what the logs say. The goal is to see the storm before it hits." },
  { building: "Airship", real: "Deploy", text: "Carries a new version from the shipyard to every island." },
  { building: "Automaton", real: "AI agent", text: "Proposes changes and asks a person before anything reaches production. It is designed to fly out and repair what a storm broke." },
] as const;

export const FORCES = [
  { name: "Storms", real: "Incidents", text: "Not in the game yet. An incident is designed to roll in as a storm: weather it fast and the city keeps its streak." },
  { name: "Pressure", real: "Load", text: "Too much steam in the pipes and something bursts. Too little and the city stalls." },
  { name: "Coal", real: "Cost", text: "Every boiler burns it. A good mayor knows where every lump goes." },
] as const;

/** The game: what makes keeping the cloud up something a team wants to do. */
export const GAME = [
  {
    name: "Uptime streaks",
    text: "Every day the city stays in the air will add to the streak. Weather a storm fast and the streak stays alive.",
  },
  {
    name: "Missions",
    text: "Setting up a city is already four missions. Next, real chores become missions too: patch the vaults, retire the old airships, add a reserve boiler before the season of storms.",
  },
  {
    name: "Storm drills",
    text: "The plan: rehearse an incident on purpose, in daylight, with nobody on the pager. Better drills, shorter real storms.",
  },
  {
    name: "A city that grows",
    text: "The city is your organization, and every project is a world around it. It is the picture of your platform, for everyone to see.",
  },
] as const;
