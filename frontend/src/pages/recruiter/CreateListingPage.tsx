import { useNavigate } from "react-router";
import { toast } from "sonner";
import ListingForm from "@/components/listing/ListingForm";
import ListingPageHeader from "@/components/listing/ListingPageHeader";
import { useListingFormData } from "@/hooks/useListingFormData";
import { usePageTitle } from "@/hooks/usePageTitle";
import { createListing, type ListingInput } from "@/lib/listingApi";

export default function CreateListingPage() {
  usePageTitle("Create Listing | KerjaReady");

  const navigate = useNavigate();
  const data = useListingFormData();

  async function publish(listing: ListingInput) {
    await createListing(listing);
    toast.success("Listing published");
    navigate("/recruiter/listings");
  }

  return (
    <div className="max-w-3xl">
      <ListingPageHeader
        title="Create Listing"
        intro="Describe the job, then confirm the skills it requires before you publish it."
      />
      <ListingForm mode="create" data={data} onSave={publish} />
    </div>
  );
}
