"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useCreateUser } from "@/hooks/use-users-management";
import {
      Dialog,
      DialogContent,
      DialogDescription,
      DialogFooter,
      DialogHeader,
      DialogTitle,
      DialogTrigger,
} from "@/components/ui/dialog";
import {
      Form,
      FormControl,
      FormField,
      FormItem,
      FormLabel,
      FormMessage,
} from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Loader2, Plus } from "lucide-react";

const formSchema = z.object({
      username: z.string().min(3, "Username must be at least 3 characters"),
      email: z.string().email("Invalid email address"),
      password: z.string().min(6, "Password must be at least 6 characters"),
      role: z.enum(["user", "admin"]),
});

interface AddUserDialogProps {
      children?: React.ReactNode;
}

export function AddUserDialog({ children }: AddUserDialogProps) {
      const [open, setOpen] = useState(false);
      const createUserMutation = useCreateUser();

      const form = useForm<z.infer<typeof formSchema>>({
            resolver: zodResolver(formSchema),
            mode: "onChange",
            defaultValues: {
                  username: "",
                  email: "",
                  password: "",
                  role: "user",
            },
      });

      function onSubmit(values: z.infer<typeof formSchema>) {
            createUserMutation.mutate(values, {
                  onSuccess: () => {
                        setOpen(false);
                        form.reset();
                  },
            });
      }

      return (
            <Dialog open={open} onOpenChange={setOpen}>
                  <DialogTrigger asChild>
                        {children || (
                              <Button className="bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white shadow-lg shadow-blue-500/20 hover:shadow-blue-500/40 transition-all duration-300 rounded-xl gap-2">
                                    <Plus className="h-4 w-4" /> Add User
                              </Button>
                        )}
                  </DialogTrigger>
                  <DialogContent className="sm:max-w-[425px]">
                        <DialogHeader>
                              <DialogTitle>Add New User</DialogTitle>
                              <DialogDescription>
                                    Create a new user account. All fields are required.
                              </DialogDescription>
                        </DialogHeader>
                        <Form {...form}>
                              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4 py-4">
                                    <FormField
                                          control={form.control}
                                          name="username"
                                          render={({ field }) => (
                                                <FormItem>
                                                      <FormLabel>Username</FormLabel>
                                                      <FormControl>
                                                            <Input placeholder="johndoe" {...field} />
                                                      </FormControl>
                                                      <FormMessage />
                                                </FormItem>
                                          )}
                                    />
                                    <FormField
                                          control={form.control}
                                          name="email"
                                          render={({ field }) => (
                                                <FormItem>
                                                      <FormLabel>Email</FormLabel>
                                                      <FormControl>
                                                            <Input placeholder="john@example.com" {...field} />
                                                      </FormControl>
                                                      <FormMessage />
                                                </FormItem>
                                          )}
                                    />
                                    <FormField
                                          control={form.control}
                                          name="password"
                                          render={({ field }) => (
                                                <FormItem>
                                                      <FormLabel>Password</FormLabel>
                                                      <FormControl>
                                                            <Input type="password" placeholder="••••••" {...field} />
                                                      </FormControl>
                                                      <FormMessage />
                                                </FormItem>
                                          )}
                                    />
                                    <FormField
                                          control={form.control}
                                          name="role"
                                          render={({ field }) => (
                                                <FormItem>
                                                      <FormLabel>Role</FormLabel>
                                                      <Select onValueChange={field.onChange} defaultValue={field.value}>
                                                            <FormControl>
                                                                  <SelectTrigger>
                                                                        <SelectValue placeholder="Select a role" />
                                                                  </SelectTrigger>
                                                            </FormControl>
                                                            <SelectContent>
                                                                  <SelectItem value="user">User</SelectItem>
                                                                  <SelectItem value="admin">Admin</SelectItem>
                                                            </SelectContent>
                                                      </Select>
                                                      <FormMessage />
                                                </FormItem>
                                          )}
                                    />
                                    <DialogFooter>
                                          <Button type="submit" disabled={createUserMutation.isPending || !form.formState.isValid}>
                                                {createUserMutation.isPending && (
                                                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                                                )}
                                                Create User
                                          </Button>
                                    </DialogFooter>
                              </form>
                        </Form>
                  </DialogContent>
            </Dialog>
      );
}
