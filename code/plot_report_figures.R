# Replot verified CSVs; do not repeat or silently alter the source cleaning.
# In RStudio: open the project folder, then source('code/plot_report_figures.R').
# In a terminal: Rscript code/plot_report_figures.R
# Only base R / grDevices are used. The delivered run used R in WebAssembly.
# Every quantity is descriptive: no independent treatment/control replication.
args <- grep('^--file=', commandArgs(), value=TRUE)
ROOT <- getOption('arran.root', if(length(args)) dirname(dirname(sub('^--file=', '', args[1]))) else '.')
ROOT <- normalizePath(ROOT)
out <- file.path(ROOT, 'visuals', 'figures')
dir.create(out, recursive=TRUE, showWarnings=FALSE)
read <- function(name) read.csv(file.path(ROOT, 'cleaned', name), fileEncoding='UTF-8-BOM', check.names=FALSE, stringsAsFactors=FALSE)
cols <- c(North='#226C78', South='#B45C30')
ink <- '#24343A'; muted <- '#66757A'; line <- '#E0E7E6'
setup <- function() par(family='Helvetica', fg=ink, col.axis=muted, col.lab=ink,
  cex=1, bty='l', las=1, xaxs='i', yaxs='i', tcl=-.25)
export_pdf <- function(name, width, height, fun) {
  pdf(file.path(out, paste0(name,'.pdf')), width=width, height=height,
      family='Helvetica', pointsize=14, useDingbats=FALSE, title=name)
  setup();fun();dev.off()
}
insects <- read('insect_events.csv')
ter <- insects[insects$protocol != 'Moth trap',]
habitats <- c('Acid grassland','Bracken','Heathland','Scrub','Bog','Woodland')

export_pdf('R01_insect_sampling_and_ticks', 9.8, 4.8, function() {
  par(mfrow=c(1,2), mar=c(4.8,7.1,3.2,.8), oma=c(2.5,0,1.5,0))
  ymax <- max(ter$caught_total, na.rm=TRUE)*1.08
  for (k in 1:2) {
    variable <- c('caught_total','caught_other')[k]
    plot(NA, xlim=c(0,ymax), ylim=c(6.5,.5), yaxt='n', ylab='',
         xlab='Individuals per sampling point', xaxt='n',cex.lab=.82)
    ticks <- pretty(c(0,ymax));ticks <- ticks[ticks>=0 & ticks<=ymax]
    abline(v=ticks, col=line, lwd=.6);axis(1,at=ticks)
    abline(h=5.5, col='#A9B5B4',lty=3)
    for (site in names(cols)) for (j in seq_along(habitats)) {
      p <- ter[ter$site==site & ter$habitat==habitats[j],]
      if(!nrow(p)) next
      offset <- if(site=='North') -.15 else .15
      jitter <- if(nrow(p)>1) seq(-.065,.065,length.out=nrow(p)) else 0
      points(p[[variable]], j+offset+jitter, pch=16,cex=.62,col=adjustcolor(cols[site],.65))
      segments(mean(p[[variable]]),j+offset-.11,mean(p[[variable]]),j+offset+.11,col=cols[site],lwd=2.4)
    }
    ns <- function(h, s) sum(ter$habitat==h & ter$site==s)
    labels <- sapply(seq_along(habitats), function(j) paste0(c('Acid grassland','Bracken','Heath','Scrub','Bog','Woodland')[j],
      ' (', ns(habitats[j],'North'), '/', ns(habitats[j],'South'), ')'))
    axis(2,at=1:6,labels=labels,tick=FALSE,cex.axis=.74,gap.axis=-1)
    title(main=c('A   All recorded catches','B   Excluding ticks')[k],adj=0,cex.main=1.1)
  }
  mtext('North',side=3,outer=TRUE,at=.44,line=.1,col=cols['North'],cex=.85)
  mtext('South',side=3,outer=TRUE,at=.58,line=.1,col=cols['South'],cex=.85)
  mtext('n = sampling points (North/South); North bog n=1; n=0 means unsampled.',side=1,outer=TRUE,line=.15,at=.02,adj=0,cex=.68,col=muted)
  mtext('Dots: points; bars: means. Woodland: branch beating; other habitats: sweep netting.',side=1,outer=TRUE,line=1.15,at=.02,adj=0,cex=.68,col=muted)
})

# Reconstruct visit label counts from occurrence rows, then check event summary.
bird <- read('bird_bat_occurrences.csv')
events <- read('bird_bat_events.csv')
pc <- events[events$protocol=='Point count',]
recount <- sapply(pc$event_id, function(id) length(unique(bird$taxon[bird$event_id==id & bird$status=='present' & !is.na(bird$taxon) & bird$taxon!=''])))
stopifnot(identical(as.integer(recount),as.integer(pc$positive_taxon_labels)))
export_pdf('R02_bird_paired_visits', 9.8, 4.3, function() {
  par(mfrow=c(1,2),mar=c(3.3,3.9,3.2,2.3),oma=c(1.2,0,0,0))
  for(site in names(cols)) {
    plot(NA,xlim=c(.8,2.45),ylim=c(0,18),xaxt='n',yaxt='n',xlab='',ylab=if(site=='North') 'Recorded taxon labels per 10-min visit' else '')
    abline(h=seq(0,18,3),col=line,lwd=.6);axis(2,at=seq(0,18,3));axis(1,at=1:2,labels=c('Morning','Afternoon'))
    for(point in sort(unique(pc$point[pc$site==site]))) {
      p <- pc[pc$point==point,];p <- p[match(c('AM','PM'),p$period),]
      stopifnot(nrow(p)==2, !anyNA(p$event_id))
      lines(1:2,p$positive_taxon_labels,col=cols[site],lwd=1.3)
      points(1:2,p$positive_taxon_labels,col=cols[site],pch=21,bg='white',lwd=1.4,cex=.95)
      text(1,p$positive_taxon_labels[1],labels=p$positive_taxon_labels[1],pos=2,cex=.8,col=cols[site])
      dy <- if(point=='S2') .55 else if(point=='S3') -.55 else 0
      text(2.07,p$positive_taxon_labels[2]+dy,labels=paste0(point,' (',p$positive_taxon_labels[2],')'),pos=4,cex=.8,col=cols[site])
    }
    title(main=paste0(if(site=='North') 'A   ' else 'B   ',site),adj=0,col.main=cols[site],cex.main=1.1)
  }
  mtext('Lines connect the same location, not independent samples. Dates, weather and app-assisted identification remain relevant.',side=1,outer=TRUE,line=.25,adj=0,cex=.68,col=muted)
})

water <- read('water_occurrences.csv'); sites <- read('water_sites.csv')
positive <- water[water$status=='present' & !is.na(water$taxon) & water$taxon!='',]
taxa <- sort(unique(positive$taxon))
# Source spelling "Emphermera" is retained; this is not a taxonomic correction.
mat <- matrix(0,nrow=nrow(sites),ncol=length(taxa),dimnames=list(sites$event_id,taxa))
for(j in seq_len(nrow(positive))) {
  i <- match(positive$event_id[j],rownames(mat));k <- match(positive$taxon[j],colnames(mat))
  mat[i,k] <- mat[i,k]+positive$quantity[j]
}
export_pdf('R03_aquatic_record_matrix', 9.8, 5.6, function() {
  par(mar=c(6.5,8.8,2.9,1.2),oma=c(1,0,0,0))
  plot(NA,xlim=c(.5,length(taxa)+.5),ylim=c(nrow(mat)+.5,.5),xaxt='n',yaxt='n',xlab='',ylab='',bty='n')
  for(i in seq_len(nrow(mat))) rect(.5,i-.47,length(taxa)+.5,i+.47,col=if(i%%2) '#F2F6F5' else 'white',border=NA)
  for(i in seq_len(nrow(mat))) for(k in seq_len(ncol(mat))) if(mat[i,k]>0) {
    points(k,i,pch=21,bg='#226C78',col='#226C78',cex=.8+.5*sqrt(mat[i,k]))
    text(k,i,labels=mat[i,k],col='white',cex=.72)
  }
  explicit_zero <- unique(water$event_id[water$status=='absent' & !is.na(water$quantity) & water$quantity==0])
  for(i in which(sites$event_id %in% explicit_zero)) {
    stopifnot(sum(mat[i,])==0)
    rect(.5,i-.47,length(taxa)+.5,i+.47,col='#E8EDF0',border=NA)
    text((length(taxa)+1)/2,i,'Sample explicitly recorded as zero',col=ink,cex=.85)
  }
  label <- sub('-INV-',' ',sites$event_id)
  label <- paste(label, ifelse(sites$protocol=='Pond dipping','pond','stream'))
  axis(2,at=seq_len(nrow(mat)),labels=label,tick=FALSE,las=1,cex.axis=.77)
  for(k in seq_along(taxa)) text(k,nrow(mat)+.65,labels=taxa[k],srt=35,adj=1,xpd=NA,cex=.78)
  abline(h=9.5,col='#8B999B',lwd=1)
  title(main='Aquatic records: pond and stream protocols retained',adj=0,cex.main=1.05)
  mtext('Numbers: individuals. Blank: no positive taxon record. Shaded: explicit zero catch. Mixed ranks retained.',side=1,outer=TRUE,line=.15,at=.02,adj=0,cex=.66,col=muted)
})

# Independent R summaries for numeric agreement with the Python pipeline.
keys <- unique(ter[c('site','habitat','protocol')]);summary_rows <- list()
for(j in seq_len(nrow(keys))) {
  p <- ter[ter$site==keys$site[j] & ter$habitat==keys$habitat[j] & ter$protocol==keys$protocol[j],]
  summary_rows[[j]] <- data.frame(keys[j,],sample_points=nrow(p),caught_total=sum(p$caught_total),caught_ticks=sum(p$caught_ticks),caught_other=sum(p$caught_other),mean_caught=mean(p$caught_total),mean_other=mean(p$caught_other))
}
write.csv(do.call(rbind,summary_rows),file.path(ROOT,'audit','r_insect_crosscheck.csv'),row.names=FALSE)
write.csv(data.frame(event_id=pc$event_id,positive_taxon_labels=recount),file.path(ROOT,'audit','r_bird_crosscheck.csv'),row.names=FALSE)
write.csv(mat,file.path(ROOT,'audit','r_aquatic_crosscheck.csv'))
writeLines(capture.output(sessionInfo()),file.path(ROOT,'audit','r_session_info.txt'))
message('Three vector PDF figures and independent numeric checks written.')

# Runtime metadata for a native Rscript or RStudio run.
writeLines(paste0('{"engine":"native R","R":"',R.version.string,'","script":"code/plot_report_figures.R","status":"executed"}'), file.path(ROOT,'audit','r_execution.json'))
