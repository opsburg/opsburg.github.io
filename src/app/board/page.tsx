import PassengerForm from "@/components/PassengerForm";
import FollowButtons from "@/components/FollowButtons";
import { pageMetadata } from "@/lib/seo";

export const metadata = pageMetadata({
  title: "Board the airship",
  description:
    "Join the Opsburg passenger list: travel with Hollis and Pip and hear first when the airship reaches the city. You can also ask to join the Friends & Family beta.",
  path: "/board",
  keywords: ["Opsburg waitlist", "Opsburg beta"],
});

export default function BoardPage() {
  return (
    <div className="max-w-2xl mx-auto px-4 py-16">
      <p className="text-copper uppercase tracking-[0.25em] text-xs font-semibold">The passenger list</p>
      <h1 className="font-display text-4xl sm:text-5xl font-bold mt-4">
        Board the <span className="brass-text">airship</span>
      </h1>
      <p className="text-ink text-lg mt-6">
        Opsburg is still in the workshop. Put your name on the manifest and you travel with Hollis and Pip. We&apos;ll
        write when the private beta opens and on the day the airship lands. Three or four emails in total, nothing else.
      </p>
      <div className="mt-10">
        <PassengerForm />
      </div>
      <p className="text-cream font-semibold mt-14">Meanwhile, follow the journey:</p>
      <FollowButtons align="start" className="mt-3" />
    </div>
  );
}
