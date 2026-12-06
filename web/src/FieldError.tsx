// Packet 013: the server's validation messages for one field, announced as an alert.
interface FieldErrorProps {
  id: string;
  messages: string[] | undefined;
}

export function FieldError({ id, messages }: FieldErrorProps) {
  if (messages === undefined || messages.length === 0) {
    return null;
  }
  return (
    <p id={id} className="field-error" role="alert">
      {messages.join(" ")}
    </p>
  );
}

// The props that link an input to its error message.
export function describedBy(id: string, messages: string[] | undefined) {
  const invalid = messages !== undefined && messages.length > 0;
  return invalid ? { "aria-invalid": true, "aria-describedby": id } : {};
}
