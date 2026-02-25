import numpy as np

'''
n = int(input())
a = input().split(" ")
int(a[i])
'''

#二维数组
# n,m,T 分别为行数 列数 以及测试数据的组数
first=input()
n,m,T = [int(i) for i in first.split()]
a = []
for i in range(m):
    a.append([int(i) for i in input().split()])


for i in range(m):
    for j in range(n):
        if(a[i][j]%7==0):
            print(0,end=" ")
        elif(a[i][j]/10==7):
            print(0,end=" ")
        elif(a[i][j]%10==7):
            print(0,end=" ")
        else:
            print(a[i][j],end=" ")
    print()


