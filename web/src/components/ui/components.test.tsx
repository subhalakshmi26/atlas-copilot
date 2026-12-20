import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  MessageBubble,
  Modal,
  Skeleton,
  Toast,
} from "./index";

describe("UI components", () => {
  it("renders a Button and supports clicks", () => {
    const handleClick = vi.fn();
    render(<Button onClick={handleClick}>Save</Button>);

    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    expect(handleClick).toHaveBeenCalledOnce();
  });

  it("disables a loading Button", () => {
    render(<Button loading>Save</Button>);
    expect(screen.getByRole("button", { name: "Loading..." })).toBeDisabled();
  });

  it("renders a Badge", () => {
    render(<Badge variant="success">Active</Badge>);
    expect(screen.getByText("Active")).toBeInTheDocument();
  });

  it("renders a Card with a title and content", () => {
    render(<Card title="Documents">Your documents</Card>);
    expect(screen.getByRole("heading", { name: "Documents" })).toBeInTheDocument();
    expect(screen.getByText("Your documents")).toBeInTheDocument();
  });

  it("renders a user MessageBubble", () => {
    render(<MessageBubble role="user">Hello Atlas</MessageBubble>);
    expect(screen.getByText("Hello Atlas")).toBeInTheDocument();
  });

  it("renders a Skeleton placeholder", () => {
    const { container } = render(<Skeleton />);
    expect(container.querySelector('[aria-hidden="true"]')).toBeInTheDocument();
  });

  it("renders a Toast notification", () => {
    render(<Toast title="Success" message="Saved successfully" />);
    expect(screen.getByRole("status")).toHaveTextContent("Saved successfully");
  });

  it("renders an EmptyState", () => {
    render(
      <EmptyState title="No documents" description="Upload your first document." />,
    );
    expect(screen.getByRole("heading", { name: "No documents" })).toBeInTheDocument();
    expect(screen.getByText("Upload your first document.")).toBeInTheDocument();
  });

  it("renders a Modal and closes it", () => {
    const handleClose = vi.fn();

    render(
      <Modal open title="Confirm action" onClose={handleClose}>
        Are you sure?
      </Modal>,
    );

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(handleClose).toHaveBeenCalledOnce();
  });

  it("does not render a closed Modal", () => {
    render(
      <Modal open={false} title="Hidden dialog" onClose={() => undefined}>
        Hidden content
      </Modal>,
    );

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
