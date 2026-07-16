import { Form as AriaForm, type FormProps as AriaFormProps } from "react-aria-components";
import { Form as ReactRouterForm, type FormProps as ReactRouterFormProps } from "react-router";

export interface FormProps extends Omit<AriaFormProps, "method" | "encType" | "action"> {
  method?: ReactRouterFormProps["method"];
  action?: ReactRouterFormProps["action"];
  encType?: ReactRouterFormProps["encType"];
  onInput?: ReactRouterFormProps["onInput"];
}

/**
 * Combines React Aria form behavior with React Router submission and navigation handling.
 *
 * @example
 * ```tsx
 * <Form method="post" action="/shares">
 *   <TextField name="title">
 *     <Label>Title</Label>
 *     <Input />
 *   </TextField>
 *   <Button type="submit">Create share</Button>
 * </Form>
 * ```
 */
export function Form(props: FormProps) {
  const { method, encType, action, onInput, ...rest } = props;
  return (
    <AriaForm
      {...rest}
      render={(renderProps) => (
        <ReactRouterForm
          {...renderProps}
          method={method}
          encType={encType}
          action={action}
          onInput={onInput}
        />
      )}
    />
  );
}
