CREATE TABLE public.warehouse_movement_event (
    movement_id bigint PRIMARY KEY REFERENCES public.warehouse_stockmovement (id) ON DELETE CASCADE,
    processed_at timestamptz
);

CREATE INDEX warehouse_movement_event_pending_idx
    ON public.warehouse_movement_event (movement_id)
    WHERE processed_at IS NULL;

CREATE FUNCTION public.warehouse_notify_movement() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO public.warehouse_movement_event (movement_id) VALUES (NEW.id);
    PERFORM pg_catalog.pg_notify('warehouse_stock_movement', NEW.id::text);
    RETURN NEW;
END;
$$;

CREATE TRIGGER warehouse_stockmovement_notify
    AFTER INSERT ON public.warehouse_stockmovement
    FOR EACH ROW EXECUTE FUNCTION public.warehouse_notify_movement();
