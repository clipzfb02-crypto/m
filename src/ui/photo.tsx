import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useRef } from "react";
import { meals } from "../data/repositories";

export function BlobImage({ blob, alt, className = "" }: { blob: Blob; alt: string; className?: string }) {
  const image = useRef<HTMLImageElement>(null);
  useEffect(() => {
    const url = URL.createObjectURL(blob);
    if (image.current) image.current.src = url;
    return () => URL.revokeObjectURL(url);
  }, [blob]);
  return <img ref={image} alt={alt} className={`bg-sunken object-cover ${className}`} />;
}

export function StoredPhoto({ id, alt, className = "" }: { id: string; alt: string; className?: string }) {
  const blob = useLiveQuery(() => meals.photo(id), [id]);
  return blob ? <BlobImage blob={blob} alt={alt} className={className} /> : <span className={`block bg-sunken ${className}`} />;
}
