# Official Odoo 19.0 (build 19.0-20261223) plus our module. The RAG index is built from this same image.
FROM odoo:19.0@sha256:ecba90513ed3f4e79e062abd52ce049391a958c2a243084ef12aec2a1d2876e2
COPY addons/ /mnt/extra-addons/
