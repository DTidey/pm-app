// Packet 165 (spec 147 section d, I4-11): the confirmation Dialog of the access section. It names
// the effect of the change before the user confirms. During the save, Cancel and Escape do
// nothing, and the confirm button stays focusable but inactive.
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { FieldError } from "./FieldError";

interface ConfirmProps {
  title: string;
  description: ReactNode;
  confirmLabel: string;
  pending: boolean;
  errors: string[];
  idBase: string;
  onConfirm: () => void;
  onClose: () => void;
  returnFocus: () => HTMLElement | null;
  // False while the dialog lacks a choice: the confirm button is inactive, Cancel still works.
  ready?: boolean;
  children?: ReactNode;
}

export function ConfirmDialog(props: ConfirmProps) {
  const { title, description, confirmLabel, pending, errors, idBase, onConfirm, onClose, returnFocus } = props;
  const inactive = pending || props.ready === false;
  return (
    <Dialog open onOpenChange={(next) => !next && !pending && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => returnFocus() ?? true}>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {props.children}
        {pending && <p role="status">Saving.</p>}
        <FieldError id={`${idBase}-error`} messages={errors} />
        <DialogFooter>
          <Button variant="outline" type="button" disabled={pending} onClick={onClose}>
            Cancel
          </Button>
          {/* Inactive, not disabled, during the save, so the focused button keeps the focus. */}
          <Button type="button" aria-disabled={inactive || undefined} onClick={() => !inactive && onConfirm()}>
            {confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
