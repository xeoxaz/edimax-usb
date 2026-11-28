obj-m += edimax_h2c.o
KDIR ?= /root/edimax-native-build/linux
all:
	$(MAKE) -C $(KDIR) LOCALVERSION= M=$(CURDIR) modules
clean:
	$(MAKE) -C $(KDIR) LOCALVERSION= M=$(CURDIR) clean
