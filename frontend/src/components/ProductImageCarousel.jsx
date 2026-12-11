import React, { useEffect, useMemo, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

export default function ProductImageCarousel({
  images = [],
  alt = "Furniture",
  preferredImageUrl = null,
  heightClass = "h-48",
  showThumbnails = false,
}) {
  const ordered = useMemo(() => {
    const list = [...(images || [])];
    list.sort((a, b) => {
      if (a.is_primary !== b.is_primary) return a.is_primary ? -1 : 1;
      return (a.display_order || 0) - (b.display_order || 0);
    });
    return list;
  }, [images]);

  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (preferredImageUrl) {
      const idx = ordered.findIndex((img) => img.image === preferredImageUrl);
      if (idx >= 0) {
        setIndex(idx);
        return;
      }
    }
    setIndex(0);
  }, [preferredImageUrl, ordered.length]);

  if (!ordered.length) return null;

  const safeIndex = index % ordered.length;
  const current = ordered[safeIndex];

  const prev = (e) => {
    e.stopPropagation();
    setIndex((i) => (i - 1 + ordered.length) % ordered.length);
  };

  const next = (e) => {
    e.stopPropagation();
    setIndex((i) => (i + 1) % ordered.length);
  };

  return (
    <div>
      <div className={`group relative overflow-hidden bg-stone-100 ${heightClass}`}>
        <img src={current.image} alt={alt} className="h-full w-full object-cover" />
        {ordered.length > 1 && (
          <>
            <button
              type="button"
              aria-label="Previous image"
              onClick={prev}
              className="absolute left-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 text-stone-800 shadow hover:bg-white"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              aria-label="Next image"
              onClick={next}
              className="absolute right-2 top-1/2 -translate-y-1/2 rounded-full bg-white/90 p-1.5 text-stone-800 shadow hover:bg-white"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
            <div className="absolute bottom-2 left-1/2 flex -translate-x-1/2 gap-1.5 rounded-full bg-black/40 px-2 py-1">
              {ordered.map((img, i) => (
                <button
                  key={img.id || i}
                  type="button"
                  aria-label={`View image ${i + 1}`}
                  onClick={(e) => {
                    e.stopPropagation();
                    setIndex(i);
                  }}
                  className={`h-1.5 w-1.5 rounded-full transition ${
                    i === safeIndex ? "bg-white" : "bg-white/50"
                  }`}
                />
              ))}
            </div>
          </>
        )}
      </div>
      {showThumbnails && ordered.length > 1 && (
        <div className="mt-2 flex gap-2 overflow-x-auto">
          {ordered.map((img, i) => (
            <button
              key={img.id || i}
              type="button"
              onClick={() => setIndex(i)}
              className={`h-12 w-12 shrink-0 overflow-hidden rounded-lg border-2 ${
                i === safeIndex ? "border-amber-700" : "border-transparent opacity-70 hover:opacity-100"
              }`}
            >
              <img src={img.image} alt={`${alt} ${i + 1}`} className="h-full w-full object-cover" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
