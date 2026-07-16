import { cx } from "class-variance-authority";
import {
  Heading as AriaHeading,
  type HeadingProps as AriaHeadingProps,
} from "react-aria-components";

export interface HeadingProps extends AriaHeadingProps {}

/**
 * Renders an accessible heading with the application's standard heading typography.
 *
 * @example
 * ```tsx
 * <Heading level={2}>Recent shares</Heading>
 * ```
 */
export function Heading({ className, ...props }: HeadingProps) {
  return <AriaHeading className={cx("mb-4 text-sm font-bold", className)} {...props} />;
}
