-- setup-v2-delta51.sql — bucket de fotos de vistoria (as policies já previam o bucket, mas ele nunca foi criado: upload falhava e a foto ficava em base64 dentro da linha)
insert into storage.buckets (id, name, public) values ('vistorias-fotos','vistorias-fotos', true) on conflict (id) do nothing;
