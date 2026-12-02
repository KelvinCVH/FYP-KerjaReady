import { Link } from "react-router";
import { ArrowLeft } from "lucide-react";

type ListingPageHeaderProps = {
  title: string;
  intro: string;
};

export default function ListingPageHeader({ title, intro }: ListingPageHeaderProps) {
  return (
    <>
      <Link
        to="/recruiter/listings"
        className="relative inline-flex items-center gap-1.5 rounded-md text-sm font-medium text-primary outline-none before:absolute before:-inset-x-1 before:-inset-y-3 before:content-[''] hover:text-primary-hover hover:underline underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
      >
        <ArrowLeft aria-hidden="true" className="size-4" />
        Listings
      </Link>

      <h1 className="mt-5 text-2xl font-semibold text-balance">{title}</h1>
      <p className="mt-2 max-w-[65ch] text-base leading-relaxed text-muted-foreground">{intro}</p>
    </>
  );
}
