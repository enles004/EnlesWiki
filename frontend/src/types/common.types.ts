export type ApiResponse<T> = {
  message: string | Record<string, any>;
  data: T | null;
};

export type Metadata = {
    total_items: number;
    total_pages: number;
    page: number;
    limit: number;
}

export type ApiResponseWithMetadata<T> = ApiResponse<T> & {
    metadata: Metadata;
};