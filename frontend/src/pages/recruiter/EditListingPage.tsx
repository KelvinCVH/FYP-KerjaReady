import { useCallback } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { CircleSlash } from "lucide-react";
import { toast } from "sonner";
import ListingForm, { ListingFormSkeleton } from "@/components/listing/ListingForm";
import ListingPageHeader from "@/components/listing/ListingPageHeader";
import ProfileLoadError from "@/components/profile/ProfileLoadError";
import SkillGapEmptyState from "@/components/skill-gap/SkillGapEmptyState";
import { Button } from "@/components/ui/button";
import { useApiData } from "@/hooks/useApiData";
import { useListingFormData } from "@/hooks/useListingFormData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { getListing, updateListing, type ListingInput, type ListingToEdit } from "@/lib/listingApi";

const LISTING_ID = /^[1-9][0-9]{0,17}$/;
const NOT_FOUND_MESSAGE = "We couldn’t find this listing.";
const LOAD_FAILED = "We couldn’t load this listing. Try again.";

function ListingNotFound() {
  return (
    <ProfileLoadError
      status={404}
      message={NOT_FOUND_MESSAGE}
      action={
        <Button asChild variant="outline">
          <Link to="/recruiter/listings">Back to Listings</Link>
        </Button>
      }
    />
  );
}

function initialFor(listing: ListingToEdit) {
  return {
    details: {
      title: listing.title,
      roleId: String(listing.role_id),
      location: listing.location,
      employmentType: listing.employment_type,
      description: listing.description,
    },
    skills: listing.skills,
    locked: listing.skills_locked,
  };
}

function EditListing({ listingId }: { listingId: string }) {
  const navigate = useNavigate();
  const load = useCallback(() => getListing(listingId), [listingId]);
  const { state: listing, retry } = useApiData(load);
  const data = useListingFormData();

  if (listing.status === "loading") return <ListingFormSkeleton />;

  if (listing.status === "error") {
    return (
      <div className="mt-5">
        {listing.httpStatus === 404 ? (
          <ListingNotFound />
        ) : (
          <ProfileLoadError
            status={listing.httpStatus}
            message={listing.httpStatus === 503 ? listing.message : LOAD_FAILED}
            onRetry={retry}
          />
        )}
      </div>
    );
  }

  const { listing_id: id, status } = listing.data;

  if (status === "closed") {
    return (
      <div className="mt-5">
        <SkillGapEmptyState
          tone="neutral"
          icon={<CircleSlash aria-hidden="true" />}
          action={
            <Button asChild>
              <Link to="/recruiter/listings">Back to Listings</Link>
            </Button>
          }
        >
          This listing is closed, so it can’t be edited.
        </SkillGapEmptyState>
      </div>
    );
  }

  async function save(input: ListingInput) {
    await updateListing(id, input);
    toast.success("Changes saved");
    navigate("/recruiter/listings");
  }

  return <ListingForm key={id} mode="edit" data={data} initial={initialFor(listing.data)} onSave={save} />;
}

export default function EditListingPage() {
  usePageTitle("Edit Listing | KerjaReady");

  const { listingId = "" } = useParams();
  const validId = LISTING_ID.test(listingId);

  return (
    <div className="max-w-3xl">
      <ListingPageHeader
        title="Edit Listing"
        intro="Update the job details and required skills. Candidates see your changes straight away."
      />
      {validId ? (
        <EditListing key={listingId} listingId={listingId} />
      ) : (
        <div className="mt-5">
          <ListingNotFound />
        </div>
      )}
    </div>
  );
}
