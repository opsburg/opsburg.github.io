import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "FAQ",
  description: "Questions about Opsburg, the platform that builds and ships your apps and AI agents and turns keeping your cloud up into a game.",
  alternates: { canonical: "/faq" },
};

const FAQS = [
  {
    q: "What is Opsburg?",
    a: "A platform that builds and ships your apps and AI agents, from the repository to your own servers or your Kubernetes, with a game on top: your stack is a flying city, and keeping it up and running is how you play. It's still in the workshop.",
  },
  {
    q: "What does it actually do?",
    a: "It creates repositories from templates on GitHub or GitLab, build pipeline included. Every version you build is registered. One click deploys it to virtual machines with Docker, or to Kubernetes through GitOps and Argo CD, one environment after the other, and you see which version runs where. To change the code, you ask an AI agent. It works on a branch of its own and waits for a person to apply the proposal.",
  },
  {
    q: "Why a game?",
    a: "Because keeping a cloud up is a lot of small chores and a few bad nights. Streaks, missions and storm drills are designed to make the chores visible and the team faster when a real storm comes.",
  },
  {
    q: "Isn't gamification just badges and leaderboards?",
    a: "That isn't the game we're building. The streak is designed to belong to the team, nobody is blamed for a storm, and the city grows with outcomes like patched services, not with busywork. More on the Why a game page.",
  },
  {
    q: "Can people who don't write code build apps with it?",
    a: "Yes, that is the idea: describe the app and an AI agent builds it from a template your team approved. The agent proposes, a person applies, and production waits for someone with the right role. More on the Vibe coding page.",
  },
  {
    q: "Is it a simulation?",
    a: "No. When you place a factory, a real service is created. When an airship takes off, a real version is built and deployed. The game is the interface, the infrastructure is yours.",
  },
  {
    q: "Who are the automatons?",
    a: "AI agents that work for your city, on the AI models you choose. They are designed to run on request or on a schedule and to propose their changes as pull requests. Reading the logs and repairing after a storm come later. Anything that touches production waits for a person's approval.",
  },
  {
    q: "I already use an AI coding agent and I have a server. What would Opsburg add?",
    a: "For one developer working alone, not much. Opsburg is designed for apps that belong to a company: environments kept in order, a database for each environment, a separate permission to reach production, a way back to the previous version and a monthly AI budget for each person. You keep your agent: it's meant to drive the platform through an MCP server.",
  },
  {
    q: "How is it different from other AI app builders?",
    a: "Many of them can copy the code to your Git too, so that isn't the difference. The difference is where the app lives. Opsburg is designed to run it on your own machines or in your own cloud, with test and production kept apart, and with a database and file storage created for each environment on servers you already have.",
  },
  {
    q: "Does it stop at writing code?",
    a: "No. Opsburg is designed to follow the whole life of an app: code, build, version, test environment, production, and back to the previous version when something goes wrong.",
  },
  {
    q: "Who checks the code the AI writes?",
    a: "A person, every time. The AI agent is designed to work on its own branch and show you a proposal. Nothing reaches the main branch until someone applies it or opens a pull request, and production needs a separate permission.",
  },
  {
    q: "Does my code go to an AI provider?",
    a: "Yes. The code the agent reads is sent to the AI model you choose, with your own key for that provider. The agent is designed to leave out the files that usually hold secrets, such as .env and .npmrc.",
  },
  {
    q: "Which stacks does it build with? Can I bring a repository I already have?",
    a: "Apps are designed to start from templates: React, Vue and Angular for the front end, and Node with Fastify, Python with FastAPI or Java with Spring Boot, Quarkus or Micronaut for services. Repositories you already have are designed to be imported, up to 20 at a time, and the platform reads the stack from files such as package.json, a Maven or Gradle build, or a Dockerfile.",
  },
  {
    q: "Can an app have a database and file storage?",
    a: "Yes, that's the idea. You connect your database servers once, PostgreSQL, MySQL, SQL Server or MongoDB, and your storage, S3 or anything compatible with it. When an app needs them, Opsburg is designed to create the database with its own user and a generated password, or a bucket for files, for each environment, and to pass the values to the app. Nobody copies a password by hand. The database server stays yours, or your cloud's.",
  },
  {
    q: "Which AI models does it use?",
    a: "The ones you choose: Claude, direct or through AWS Bedrock or Azure, GPT through Azure OpenAI, or Gemini. Each person has a monthly limit.",
  },
  {
    q: "Can I host it myself?",
    a: "Yes, that is the plan: one container, or a Helm chart on your Kubernetes.",
  },
  {
    q: "Can it run without any cloud? Can I use a local AI model?",
    a: "Without a cloud, yes, with one exception. The console is designed to run on a machine you own, from a Docker image or a Helm chart. Your apps go on virtual machines with Docker or on Kubernetes, your code on a GitLab or a GitHub Enterprise Server you host, and databases and file storage on your own servers. The exception is the AI model: today it's an external service, and you choose which one. If you already use a cloud, Opsburg is designed to work with its databases, storage and clusters.",
  },
  {
    q: "Do I need Kubernetes?",
    a: "No. Opsburg is designed to deploy to virtual machines with Docker too. Kubernetes is for teams that already run it.",
  },
  {
    q: "Can I play it today?",
    a: "Not yet. Opsburg is in the workshop. Join the passenger list to hear when it opens, and follow the journey on Instagram, X, Bluesky and Threads to see it take shape.",
  },
] as const;

export default function FaqPage() {
  return (
    <div className="max-w-3xl mx-auto px-4 py-16">
      <h1 className="font-display text-4xl font-bold">Frequently asked questions</h1>
      <div className="mt-10 space-y-3">
        {FAQS.map((item) => (
          <details key={item.q} className="group rounded-lg brass-border bg-sky-deep/50 p-5">
            <summary className="cursor-pointer font-semibold list-none flex justify-between gap-4">
              {item.q}
              <span className="text-brass group-open:rotate-45 transition-transform" aria-hidden="true">
                +
              </span>
            </summary>
            <p className="text-ink mt-3">{item.a}</p>
          </details>
        ))}
      </div>
    </div>
  );
}
