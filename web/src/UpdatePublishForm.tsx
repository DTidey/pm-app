// Packet 160 (01 section 2.2, AC-10, LIF-03, DEC-62.11): the publish form of the written updates
// section. Only the owner and administrators see it, and only on a project that is not archived.
// The body is required and has at most 10,000 characters. The text stays after every refusal.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type ApiResult, type OnSignedOut, type SessionHandle, currentSession } from "./api";
import { FieldError } from "./FieldError";
import { UPDATE_BODY_MAX, type UpdateView, publishUpdate } from "./updatesApi";
import { UpdateTextField, textErrors } from "./UpdateTextField";

interface UpdatePublishFormProps {
  projectId: string;
  csrfToken: string;
  // A publish starts: the section clears its status line.
  onStart: () => void;
  onPublished: (session: SessionHandle | null) => void;
  // A denial: the project page reads again, so the form leaves when the reader lost the authority.
  onDenied: () => void;
  onSignedOut: OnSignedOut;
}

interface PublishErrors {
  form?: string[];
  body?: string[];
}

function answerErrors(result: ApiResult<UpdateView>): PublishErrors {
  if (result.kind === "invalid") {
    return { form: ["Check the update text."] };
  }
  if (result.kind === "forbidden") {
    return { form: ["You cannot publish an update on this project."] };
  }
  if (result.kind === "not-found") {
    return { form: ["This project is no longer available."] };
  }
  return { form: ["The update was not published. Try again."] };
}

function useMounted() {
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  return mounted;
}

// The draft and the answers of one publish. A second press during a pending publish sends nothing.
function usePublishFlow(props: UpdatePublishFormProps) {
  const { projectId, csrfToken, onStart, onPublished, onDenied, onSignedOut } = props;
  const [body, setBody] = useState("");
  const [errors, setErrors] = useState<PublishErrors>({});
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const mounted = useMounted();

  const publish = async () => {
    if (pendingRef.current) {
      return;
    }
    const local = textErrors(body, UPDATE_BODY_MAX, "Enter the update text.", "update");
    if (local !== undefined) {
      setErrors({ body: local });
      return;
    }
    pendingRef.current = true;
    setPending(true);
    setErrors({});
    onStart();
    const session = currentSession();
    const result = await publishUpdate(projectId, body, csrfToken);
    pendingRef.current = false;
    if (!mounted.current) {
      return;
    }
    setPending(false);
    if (result.kind === "ok") {
      setBody("");
      onPublished(session);
    } else if (result.kind === "signed-out") {
      onSignedOut(result.reason);
    } else {
      setErrors(answerErrors(result));
      if (result.kind === "forbidden" || result.kind === "not-found") {
        onDenied();
      }
    }
  };
  return { body, setBody, errors, pending, publish };
}

export function UpdatePublishForm(props: UpdatePublishFormProps) {
  const { body, setBody, errors, pending, publish } = usePublishFlow(props);
  return (
    <form aria-label="Publish an update" onSubmit={(event) => { event.preventDefault(); void publish(); }} noValidate>
      {pending && <p role="status">Publishing.</p>}
      <FieldError id="update-publish-error" messages={errors.form} />
      <UpdateTextField
        id="update-publish-body"
        label="New update"
        value={body}
        max={UPDATE_BODY_MAX}
        errors={errors.body}
        readOnly={pending}
        onChange={setBody}
      />
      <div className="actions">
        {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
        <Button type="submit" aria-disabled={pending || undefined}>
          Publish update
        </Button>
      </div>
    </form>
  );
}
